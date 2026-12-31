from pathlib import Path

import pytest
from pydantic import ValidationError

from ui_test_healer.config import HealerConfig, editable_path, load_config

CONFIG = HealerConfig(
    editable_paths=('src/app_tests/*.py',), protected_paths=('tests/**', 'src/app_tests/api.py')
)


def test_project_without_configuration_gets_defaults(tmp_path: Path) -> None:
    assert load_config(tmp_path) == HealerConfig()


def test_misspelled_option_is_rejected(tmp_path: Path) -> None:
    (tmp_path / 'pyproject.toml').write_text('[tool.ui-test-healer]\neditable_path = ["src"]\n')
    with pytest.raises(ValidationError):
        load_config(tmp_path)


@pytest.mark.parametrize(
    ('path', 'expected'),
    [
        ('src/app_tests/login.py', 'src/app_tests/login.py'),
        ('src/app_tests/../app_tests/login.py', 'src/app_tests/login.py'),
        ('src/app_tests/api.py', None),
        ('src/app_tests/nested/login.py', None),
        ('src/app_tests/../../tests/test_login.py', None),
        ('tests/test_login.py', None),
        ('../outside.py', None),
        ('/etc/passwd', None),
    ],
)
def test_only_unprotected_matching_paths_are_editable(
    tmp_path: Path, path: str, expected: str | None
) -> None:
    assert editable_path(Path(path), tmp_path, CONFIG) == expected


def test_link_to_a_protected_file_is_not_editable(tmp_path: Path) -> None:
    pages = tmp_path / 'src/app_tests'
    pages.mkdir(parents=True)
    (pages / 'api.py').touch()
    (pages / 'link.py').symlink_to(pages / 'api.py')
    assert editable_path(Path('src/app_tests/link.py'), tmp_path, CONFIG) is None
