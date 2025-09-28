import argparse
import logging
import sys

from agent.config import AgentConfig
from agent.client import OpenRouterClient
from agent.session import AgentSession, DEFAULT_SYSTEM_PROMPT


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI agent entry point")
    parser.add_argument("prompt", nargs="?", help="Initial user prompt")
    parser.add_argument(
        "--no-interactive",
        action="store_true",
        help="Disable interactive follow-up prompts",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging and tool output",
    )
    parser.add_argument(
        "--system-prompt",
        help="Override the default system prompt",
    )
    return parser.parse_args()


def configure_logging(verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def main() -> int:
    args = parse_args()
    configure_logging(args.verbose)

    try:
        config = AgentConfig.from_env(
            verbose=args.verbose,
            interactive=not args.no_interactive,
        )
    except ValueError as exc:
        logging.error(str(exc))
        return 1

    system_prompt = args.system_prompt or DEFAULT_SYSTEM_PROMPT
    client = OpenRouterClient(config)
    session = AgentSession(config, client, system_prompt=system_prompt)

    if not config.interactive and not args.prompt:
        logging.error("Interactive mode disabled and no prompt supplied")
        return 1

    session.conversation_loop(args.prompt)
    return 0


if __name__ == "__main__":
    sys.exit(main())

