"""Project configuration and environment settings for the healer."""

import tomllib
from pathlib import Path, PurePosixPath

from pydantic import BaseModel, ConfigDict
from pydantic_settings import BaseSettings, SettingsConfigDict

CONFIG_TABLE = 'ui-test-healer'


class HealerConfig(BaseModel):
    """What a project tells the healer, read from `[tool.ui-test-healer]` in `pyproject.toml`.

    Paths are glob patterns relative to the project root. The `app_*` options and
    `verified_version` are only needed to compare versions of the application's source.
    """

    model_config = ConfigDict(extra='forbid', frozen=True)

    editable_paths: tuple[str, ...] = ()
    protected_paths: tuple[str, ...] = ()
    app_repo: str | None = None
    app_tag_format: str = '{version}'
    app_source_paths: tuple[str, ...] = ()
    verified_version: str | None = None


class HealerSettings(BaseSettings):
    """Environment settings, such as `HEALER_API_ENABLED`."""

    model_config = SettingsConfigDict(env_prefix='HEALER_', env_file='.env', extra='ignore')

    api_enabled: bool = False
    model: str = 'claude-opus-5-6'
    evidence_dir: Path = Path('heal-evidence')


def load_config(project_root: Path) -> HealerConfig:
    """Read the project's healer configuration, or use the defaults if it has none."""
    project_file = project_root / 'pyproject.toml'
    if not project_file.exists():
        return HealerConfig()
    tools = tomllib.loads(project_file.read_text(encoding='utf-8')).get('tool', {})
    return HealerConfig.model_validate(tools.get(CONFIG_TABLE, {}))


def editable_path(path: Path, project_root: Path, config: HealerConfig) -> str | None:
    """Return the path relative to the project root if the healer may edit it, else None.

    Links and `..` are resolved first, so a path cannot lead out of the allowed folders.
    """
    root = project_root.resolve()
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root):
        return None
    relative = PurePosixPath(resolved.relative_to(root).as_posix())
    if _matches_any(relative, config.protected_paths):
        return None
    return str(relative) if _matches_any(relative, config.editable_paths) else None


def _matches_any(path: PurePosixPath, patterns: tuple[str, ...]) -> bool:
    return any(path.full_match(pattern) for pattern in patterns)
