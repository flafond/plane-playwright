import json
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from ui_test_healer import __main__ as command
from ui_test_healer.config import HealerConfig
from ui_test_healer.evidence import FAILURE_FILE, FailureRecord, PageEvidence, SourceFrame
from ui_test_healer.proposer import (
    Diagnosis,
    Edit,
    Label,
    ProposalError,
    build_proposal,
    propose_fix,
)

CONFIG = HealerConfig(
    editable_paths=('pages/*.py',), protected_paths=('pages/api.py',), verified_version='1.0'
)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Create a project with one page object and one protected file."""
    pages = tmp_path / 'pages'
    pages.mkdir()
    (pages / 'login.py').write_text("click('Sign in')\nclick('Next')\nclick('Next')\n")
    (pages / 'api.py').write_text("call('Sign in')\n")
    return tmp_path


def diagnose(
    label: Label = Label.LOCATOR_DRIFT,
    path: str = 'pages/login.py',
    old_text: str = 'Sign in',
    citation: str | None = None,
) -> Diagnosis:
    """Build a model answer with a single edit."""
    edit = Edit(path=path, old_text=old_text, new_text='Log in')
    return Diagnosis(label=label, explanation='Renamed', citation=citation, edits=[edit])


@pytest.mark.parametrize('label', [Label.LOCATOR_DRIFT, Label.TEST_DEFECT])
def test_allowed_edit_becomes_a_patch(project: Path, label: Label) -> None:
    proposal = build_proposal(diagnose(label=label), project, CONFIG)
    assert "-click('Sign in')\n+click('Log in')\n" in proposal.patch
    assert 'Sign in' in (project / 'pages/login.py').read_text()


@pytest.mark.parametrize(
    'diagnosis',
    [
        diagnose(path='pages/api.py'),
        diagnose(path='../elsewhere.py'),
        diagnose(old_text='Next'),
        diagnose(old_text='Missing'),
        diagnose(label=Label.APP_BUG),
        diagnose(label=Label.PROCESS_CHANGE),
    ],
    ids=['protected', 'outside', 'ambiguous', 'missing', 'unfixable_label', 'no_citation'],
)
def test_answer_that_breaks_a_rule_is_rejected(project: Path, diagnosis: Diagnosis) -> None:
    with pytest.raises(ProposalError):
        build_proposal(diagnosis, project, CONFIG)


def test_proposal_is_saved_from_the_model_answer(project: Path) -> None:
    evidence = project / 'evidence'
    evidence.mkdir()
    (evidence / 'aria.yaml').write_text('- button "Log in"')
    frame = SourceFrame(path='pages/login.py', line=1, function='sign_in', code='click()')
    page = PageEvidence(url='http://app/', aria_file='aria.yaml')
    record = FailureRecord(test_id='test_login', error='Timeout', frames=[frame], pages=[page])
    (evidence / FAILURE_FILE).write_text(record.model_dump_json())
    client = MagicMock()
    client.beta.messages.parse.return_value = MagicMock(
        stop_reason='end_turn', parsed_output=diagnose()
    )

    proposal_file = propose_fix(evidence, project, CONFIG, client, 'some-model')

    assert json.loads(proposal_file.read_text())['label'] == 'locator_drift'
    prompt = client.beta.messages.parse.call_args.kwargs['messages'][0]['content']
    assert set(json.loads(prompt)['page_objects']) == {'pages/login.py'}
    assert json.loads(prompt)['verified_version'] == '1.0'
    assert 'Log in' in prompt


def test_disabled_api_neither_loads_the_sdk_nor_sends_anything(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    propose = MagicMock()
    monkeypatch.setenv('HEALER_API_ENABLED', 'false')
    monkeypatch.setattr(command, 'propose_fix', propose)
    monkeypatch.delitem(sys.modules, 'anthropic', raising=False)

    assert command.main([str(tmp_path)]) != 0

    propose.assert_not_called()
    assert 'anthropic' not in sys.modules
    assert 'disabled' in capsys.readouterr().err
