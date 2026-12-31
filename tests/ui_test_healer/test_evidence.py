from pathlib import Path
from unittest.mock import MagicMock

from ui_test_healer.evidence import FAILURE_FILE, EvidenceWriter, FailureRecord, evidence_folder


def test_capture_errors_are_recorded_and_the_rest_is_saved(tmp_path: Path) -> None:
    page = MagicMock(url='http://app/')
    page.locator.return_value.aria_snapshot.side_effect = RuntimeError('page crashed')
    page.evaluate.return_value = '<p>Hello</p>'
    page.screenshot.return_value = b'image'

    def fail_to_get_version() -> str:
        raise ConnectionError('server is down')

    folder = tmp_path / 'evidence'
    record = FailureRecord(test_id='test_login', error='Timeout')
    EvidenceWriter(folder, record).write([page], tmp_path, fail_to_get_version)

    saved = FailureRecord.model_validate_json((folder / FAILURE_FILE).read_text())
    assert saved.error == 'Timeout'
    assert saved.pages[0].aria_file is None
    assert (folder / 'dom.html').read_text() == '<p>Hello</p>'
    assert (folder / 'screenshot.png').read_bytes() == b'image'
    errors = '\n'.join(saved.capture_errors)
    assert 'page crashed' in errors
    assert 'server is down' in errors


def test_long_test_ids_get_short_distinct_folders(tmp_path: Path) -> None:
    folders = {evidence_folder(tmp_path, 'test_' + 'x' * 300 + suffix) for suffix in 'ab'}
    assert len(folders) == 2
    assert all(len(folder.name) < 120 for folder in folders)
