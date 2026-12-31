"""Pytest plugin that saves evidence when a UI test fails. It never changes a test's outcome."""

import sysconfig
from collections.abc import Generator
from pathlib import Path

import pytest

from ui_test_healer.config import HealerSettings
from ui_test_healer.evidence import (
    EvidenceWriter,
    FailureRecord,
    SourceFrame,
    evidence_folder,
    find_pages,
)

REPORT_SECTION = 'Healing evidence'
LIBRARY_PATHS = tuple(Path(sysconfig.get_path(name)) for name in ('stdlib', 'purelib', 'platlib'))


class HealerHooks:
    """Hooks that a project can implement in its `conftest.py`."""

    @pytest.hookspec(firstresult=True)
    def pytest_ui_healer_app_version(self, config: pytest.Config) -> str | None:
        """Return the version of the application under test."""


def pytest_addhooks(pluginmanager: pytest.PytestPluginManager) -> None:
    """Register the hooks that projects can implement."""
    pluginmanager.add_hookspecs(HealerHooks)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    """Save evidence if the test body failed, before fixture teardown closes its pages."""
    report = yield
    if report.when == 'call' and report.failed and call.excinfo is not None:
        report.sections.append((REPORT_SECTION, _describe_capture(item, call.excinfo)))
    return report


def _describe_capture(item: pytest.Item, exception: pytest.ExceptionInfo[BaseException]) -> str:
    try:
        folder = _capture(item, exception)
    # A healer problem must not replace the test's own error.
    except Exception as error:  # noqa: BLE001
        return f'Could not save evidence: {error}'
    return f'Saved to {folder}' if folder else 'Not saved: the test has no open page'


def _capture(item: pytest.Item, exception: pytest.ExceptionInfo[BaseException]) -> Path | None:
    pages = find_pages(getattr(item, 'funcargs', {}).values())
    if not pages:
        return None
    root = item.config.rootpath
    record = FailureRecord(
        test_id=item.nodeid,
        error=exception.exconly(),
        frames=_project_frames(exception, root),
    )
    folder = evidence_folder(root / HealerSettings().evidence_dir, item.nodeid)
    EvidenceWriter(folder, record).write(
        pages,
        project_root=root,
        app_version=lambda: item.config.hook.pytest_ui_healer_app_version(config=item.config),
    )
    return folder


def _project_frames(
    exception: pytest.ExceptionInfo[BaseException], root: Path
) -> list[SourceFrame]:
    return [
        SourceFrame(
            path=path.relative_to(root).as_posix(),
            line=entry.lineno + 1,
            function=entry.name,
            code=str(entry.statement).strip(),
        )
        for entry in exception.traceback
        if _is_project_code(path := Path(entry.path), root)
    ]


def _is_project_code(path: Path, root: Path) -> bool:
    # A virtual environment is often inside the project folder.
    return path.is_relative_to(root) and not any(map(path.is_relative_to, LIBRARY_PATHS))
