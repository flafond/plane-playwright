"""Checks that the healer can be moved to another project."""

from pathlib import Path

import pytest

import ui_test_healer
from ui_test_healer.evidence import FAILURE_FILE, FailureRecord

pytest_plugins = ['pytester']

# Pytester replaces the home folder, where Playwright looks for its browsers.
BROWSERS_PATH = Path.home() / '.cache/ms-playwright'

PROJECT_FILE = """
[tool.ui-test-healer]
editable_paths = ["screens/*.py"]
"""
PAGE_OBJECT = """
def sign_in(tab):
    tab.get_by_role('button', name='Sign in').click(timeout=200)
"""
CONFTEST = """
import pytest

pytest_plugins = ['ui_test_healer.plugin']

@pytest.fixture
def shop_tab(new_context):
    tab = new_context().new_page()
    tab.set_content('<title>Shop</title><button class="wide">Log in</button>'
                    '<svg><title>Cart</title><path d="M0 0"/></svg><script>let a</script>')
    return tab
"""
TEST_FILE = """
from screens.login import sign_in

def test_sign_in(shop_tab):
    sign_in(shop_tab)

def test_without_a_page():
    assert False
"""


def test_healer_source_does_not_mention_this_application() -> None:
    package = Path(ui_test_healer.__file__).parent
    mentions = [
        file.name
        for file in package.rglob('*')
        if file.suffix in {'.py', '.md'} and 'plane' in file.read_text('utf-8').lower()
    ]
    assert mentions == []


def test_another_project_gets_evidence(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv('PLAYWRIGHT_BROWSERS_PATH', str(BROWSERS_PATH))
    monkeypatch.delenv('HEALER_EVIDENCE_DIR', raising=False)
    pytester.makepyprojecttoml(PROJECT_FILE)
    pytester.makeconftest(CONFTEST)
    pytester.makepyfile(TEST_FILE)
    pytester.mkpydir('screens').joinpath('login.py').write_text(PAGE_OBJECT)
    pytester.syspathinsert()

    result = pytester.runpytest_subprocess()

    result.assert_outcomes(failed=2)
    result.stdout.fnmatch_lines(['*Not saved: the test has no open page*'])
    [folder] = (pytester.path / 'heal-evidence').iterdir()
    record = FailureRecord.model_validate_json((folder / FAILURE_FILE).read_text())
    assert [(frame.path, frame.function) for frame in record.frames] == [
        ('test_another_project_gets_evidence.py', 'test_sign_in'),
        ('screens/login.py', 'sign_in'),
    ]
    assert 'Timeout' in record.error
    assert 'waiting for get_by_role' in record.error
    assert 'run_async' not in record.error
    assert record.app_version is None
    assert 'button "Log in"' in (folder / 'aria.yaml').read_text()
    dom = (folder / 'dom.html').read_text()
    assert '<button>Log in</button><svg><title>Cart</title></svg>' in dom
    assert 'script' not in dom
    assert (folder / 'screenshot.png').stat().st_size > 0
