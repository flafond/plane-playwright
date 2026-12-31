"""Asks the Claude API for a page object fix. A skeleton for future CI use, disabled by default.

It writes a proposal and changes nothing else. Not built yet: applying the proposal, rerunning
tests, comparing application source, and opening pull requests.
"""

import json
from difflib import unified_diff
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING

from pydantic import BaseModel

from ui_test_healer.config import HealerConfig, editable_path
from ui_test_healer.evidence import FAILURE_FILE, FailureRecord

if TYPE_CHECKING:
    from anthropic import Anthropic

PROPOSAL_FILE = 'proposal.json'
RULES_FILE = Path(__file__).with_name('rules.md')
MAX_TOKENS = 16_000
FALLBACK_BETA = 'server-side-fallback-2026-07-01'
OUTPUT_INSTRUCTIONS = """
## Your answer

You see one failure's evidence and the page objects it passed through. You cannot run anything or
see the application's source, so use `unclear` when those would be needed to decide.

Give a fix as edits. Each `old_text` must occur exactly once in its file, copied exactly. Return no
edits for a label that gets no fix.
"""


class ProposalError(Exception):
    """The evidence or the model's answer cannot be used."""


class Label(StrEnum):
    """Why a test failed. `rules.md` defines each label."""

    LOCATOR_DRIFT = 'locator_drift'
    PROCESS_CHANGE = 'process_change'
    TEST_DEFECT = 'test_defect'
    APP_BUG = 'app_bug'
    FLAKY_OR_ENVIRONMENT = 'flaky_or_environment'
    UNCLEAR = 'unclear'


FIXABLE_LABELS = frozenset({Label.LOCATOR_DRIFT, Label.PROCESS_CHANGE, Label.TEST_DEFECT})


class Edit(BaseModel):
    """A replacement of one exact piece of text in a file."""

    path: str
    old_text: str
    new_text: str


class Diagnosis(BaseModel):
    """The model's answer."""

    label: Label
    explanation: str
    citation: str | None
    edits: list[Edit]


class Proposal(BaseModel):
    """A checked diagnosis with its edits as a patch, saved as `proposal.json`."""

    label: Label
    explanation: str
    citation: str | None
    patch: str


def propose_fix(
    evidence: Path, project_root: Path, config: HealerConfig, client: Anthropic, model: str
) -> Path:
    """Diagnose a failure, check the answer against the rules, and save it with the evidence."""
    prompt = build_prompt(evidence, project_root, config)
    diagnosis = request_diagnosis(client, model, prompt)
    proposal = build_proposal(diagnosis, project_root, config)
    proposal_file = evidence / PROPOSAL_FILE
    proposal_file.write_text(proposal.model_dump_json(indent=2), encoding='utf-8')
    return proposal_file


def build_prompt(evidence: Path, project_root: Path, config: HealerConfig) -> str:
    """Combine the evidence, last verified version and page objects into one JSON document."""
    record = FailureRecord.model_validate_json((evidence / FAILURE_FILE).read_text('utf-8'))
    paths = {
        path
        for frame in record.frames
        if (path := editable_path(Path(frame.path), project_root, config))
    }
    if not paths:
        raise ProposalError('The failure did not pass through any file the healer may edit.')
    return json.dumps(
        {
            'failure': record.model_dump(mode='json'),
            'verified_version': config.verified_version,
            'accessibility_snapshots': {
                page.aria_file: (evidence / page.aria_file).read_text('utf-8')
                for page in record.pages
                if page.aria_file
            },
            'page_objects': {
                path: (project_root / path).read_text('utf-8') for path in sorted(paths)
            },
        },
        indent=2,
    )


def request_diagnosis(client: Anthropic, model: str, prompt: str) -> Diagnosis:
    """Send the evidence to the model and return its structured answer."""
    response = client.beta.messages.parse(
        model=model,
        max_tokens=MAX_TOKENS,
        system=RULES_FILE.read_text('utf-8') + OUTPUT_INSTRUCTIONS,
        messages=[{'role': 'user', 'content': prompt}],
        output_config={'effort': 'medium'},
        output_format=Diagnosis,
        betas=[FALLBACK_BETA],
        fallbacks='default',
    )
    if response.stop_reason != 'end_turn' or response.parsed_output is None:
        raise ProposalError(f'The model gave no usable answer: {response.stop_reason}')
    return response.parsed_output


def build_proposal(diagnosis: Diagnosis, project_root: Path, config: HealerConfig) -> Proposal:
    """Check a diagnosis against the rules that code can enforce, and turn its edits into a patch."""
    if diagnosis.edits and diagnosis.label not in FIXABLE_LABELS:
        raise ProposalError(f'A fix is not allowed for the label {diagnosis.label}.')
    if diagnosis.label == Label.PROCESS_CHANGE and not diagnosis.citation:
        raise ProposalError('A process change needs a citation.')
    return Proposal(
        label=diagnosis.label,
        explanation=diagnosis.explanation,
        citation=diagnosis.citation,
        patch=_build_patch(diagnosis.edits, project_root, config),
    )


def _build_patch(edits: list[Edit], project_root: Path, config: HealerConfig) -> str:
    originals: dict[str, str] = {}
    updated: dict[str, str] = {}
    for edit in edits:
        path = editable_path(Path(edit.path), project_root, config)
        if path is None:
            raise ProposalError(f'The fix edits a file that is not allowed: {edit.path}')
        if path not in originals:
            originals[path] = updated[path] = (project_root / path).read_text('utf-8')
        updated[path] = _apply_edit(updated[path], edit)
    return ''.join(_diff_file(path, originals[path], updated[path]) for path in originals)


def _apply_edit(content: str, edit: Edit) -> str:
    if content.count(edit.old_text) != 1:
        raise ProposalError(f'The text to replace must occur exactly once in {edit.path}.')
    return content.replace(edit.old_text, edit.new_text)


def _diff_file(path: str, original: str, updated: str) -> str:
    return ''.join(
        unified_diff(
            original.splitlines(keepends=True),
            updated.splitlines(keepends=True),
            fromfile=f'a/{path}',
            tofile=f'b/{path}',
        )
    )
