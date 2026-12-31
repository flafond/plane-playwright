"""Command line entry point: `python -m ui_test_healer <evidence-folder>`."""

import argparse
import sys
from pathlib import Path

from pydantic import ValidationError

from ui_test_healer.config import HealerSettings, load_config
from ui_test_healer.proposer import ProposalError, propose_fix

DISABLED_MESSAGE = """The healer's API mode is disabled, so nothing was sent.
To enable it, set HEALER_API_ENABLED=true and install the `anthropic` package. It sends the page
content and page object source in the evidence to the Claude API, which bills for each request."""


def main(arguments: list[str] | None = None) -> int:
    """Propose a fix for one failure and return the process exit code."""
    parser = argparse.ArgumentParser(prog='ui_test_healer', description=main.__doc__)
    parser.add_argument('evidence', type=Path, help='folder holding the failure evidence')
    evidence = parser.parse_args(arguments).evidence
    settings = HealerSettings()
    if not settings.api_enabled:
        print(DISABLED_MESSAGE, file=sys.stderr)
        return 1
    return _run(evidence, settings.model)


def _run(evidence: Path, model: str) -> int:
    # Imported here because the package is optional and API mode is normally disabled.
    try:
        import anthropic
    except ImportError:
        print('API mode needs the `anthropic` package.', file=sys.stderr)
        return 1

    project_root = Path.cwd()
    try:
        proposal_file = propose_fix(
            evidence, project_root, load_config(project_root), anthropic.Anthropic(), model
        )
    except (ProposalError, OSError, ValidationError, anthropic.AnthropicError) as error:
        print(f'No proposal: {error}', file=sys.stderr)
        return 1
    print(f'Proposal saved to {proposal_file}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
