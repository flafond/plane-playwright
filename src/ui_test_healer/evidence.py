"""Collects evidence about a failed UI test while its pages are still open."""

import shutil
import subprocess
from collections.abc import Callable, Iterable
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from playwright.sync_api import BrowserContext, Page
from pydantic import BaseModel, Field
from slugify import slugify

FAILURE_FILE = 'failure.json'
CAPTURE_TIMEOUT_MS = 5_000
MAX_SLUG_LENGTH = 100

# Icon drawings, styling and scripts are most of a page's markup but say little about locators.
# The copy belongs to a separate document, so cleaning it cannot change the page or load anything.
CLEAN_DOM_SCRIPT = """() => {
    const body = document.implementation.createHTMLDocument().importNode(document.body, true);
    body.querySelectorAll('script, style, noscript').forEach(element => element.remove());
    // An icon's title can be its accessible name.
    body.querySelectorAll('svg').forEach(icon =>
        icon.replaceChildren(...icon.querySelectorAll('title')));
    for (const element of [body, ...body.querySelectorAll('*')]) {
        ['class', 'style', 'srcset'].forEach(name => element.removeAttribute(name));
        if (element.getAttribute('src')?.startsWith('data:')) element.removeAttribute('src');
    }
    return body.outerHTML;
}"""


class SourceFrame(BaseModel):
    """A traceback step inside the project's own code."""

    path: str
    line: int
    function: str
    code: str


class PageEvidence(BaseModel):
    """What was saved for one open page. A file is None if it could not be captured."""

    url: str
    aria_file: str | None = None
    dom_file: str | None = None
    screenshot_file: str | None = None


class FailureRecord(BaseModel):
    """Everything known about a failure, saved as `failure.json`.

    `error` is the exception's message. `frames` runs from the test to the call that failed, leaving
    out library code.
    """

    test_id: str
    error: str
    frames: list[SourceFrame] = Field(default_factory=list)
    captured_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    git_commit: str | None = None
    app_version: str | None = None
    pages: list[PageEvidence] = Field(default_factory=list)
    capture_errors: list[str] = Field(default_factory=list)


class EvidenceWriter:
    """Writes one failure's evidence, noting each item that fails instead of raising."""

    def __init__(self, folder: Path, record: FailureRecord) -> None:
        self.folder = folder
        self.record = record

    def write(
        self, pages: Iterable[Page], project_root: Path, app_version: Callable[[], str | None]
    ) -> None:
        """Replace any earlier evidence for this test with the current failure's."""
        shutil.rmtree(self.folder, ignore_errors=True)
        self.folder.mkdir(parents=True)
        self.record.git_commit = self._attempt('git commit', lambda: _git_commit(project_root))
        self.record.app_version = self._attempt('app version', app_version)
        for number, page in enumerate(pages, start=1):
            self.record.pages.append(self._capture_page(page, number))
        record_json = self.record.model_dump_json(indent=2)
        (self.folder / FAILURE_FILE).write_text(record_json, encoding='utf-8')

    def _capture_page(self, page: Page, number: int) -> PageEvidence:
        suffix = '' if number == 1 else f'-{number}'
        return PageEvidence(
            url=page.url,
            aria_file=self._save(
                f'aria{suffix}.yaml',
                lambda: page.locator('body').aria_snapshot(timeout=CAPTURE_TIMEOUT_MS).encode(),
            ),
            dom_file=self._save(
                f'dom{suffix}.html', lambda: page.evaluate(CLEAN_DOM_SCRIPT).encode()
            ),
            screenshot_file=self._save(
                f'screenshot{suffix}.png', lambda: page.screenshot(timeout=CAPTURE_TIMEOUT_MS)
            ),
        )

    def _save(self, name: str, capture: Callable[[], bytes]) -> str | None:
        content = self._attempt(name, capture)
        if content is None:
            return None
        (self.folder / name).write_bytes(content)
        return name

    def _attempt[T](self, name: str, action: Callable[[], T]) -> T | None:
        try:
            return action()
        # Evidence is best effort, and the test's own error matters more.
        except Exception as error:  # noqa: BLE001
            self.record.capture_errors.append(f'{name}: {error}')
            return None


def evidence_folder(evidence_dir: Path, test_id: str) -> Path:
    """Return the folder for a test's evidence, keeping long names short but distinct."""
    slug = slugify(test_id)
    if len(slug) > MAX_SLUG_LENGTH:
        slug = f'{slug[:MAX_SLUG_LENGTH]}-{sha256(test_id.encode()).hexdigest()[:8]}'
    return evidence_dir / slug


def find_pages(fixture_values: Iterable[object]) -> list[Page]:
    """Find every open page belonging to the pages and contexts among a test's fixtures."""
    contexts: list[BrowserContext] = []
    for value in fixture_values:
        context = value.context if isinstance(value, Page) else value
        if isinstance(context, BrowserContext) and context not in contexts:
            contexts.append(context)
    return [page for context in contexts for page in context.pages]


def _git_commit(project_root: Path) -> str:
    result = subprocess.run(
        ['git', 'rev-parse', 'HEAD'],
        cwd=project_root,
        capture_output=True,
        check=True,
        text=True,
        timeout=10,
    )
    return result.stdout.strip()
