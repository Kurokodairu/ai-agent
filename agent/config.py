from dataclasses import dataclass
from typing import Optional
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class AgentConfig:
    api_key: str
    base_url: str
    model: str
    request_timeout: float = 30.0
    max_retries: int = 3
    working_directory: str = "calculator"
    max_chars: int = 10000
    interactive: bool = True
    verbose: bool = False

    @classmethod
    def from_env(cls, *, verbose: Optional[bool] = None, interactive: Optional[bool] = None) -> "AgentConfig":
        api_key = os.environ.get("API_KEY")
        if not api_key:
            raise ValueError("API_KEY not found in environment")

        base_url = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1/chat/completions")
        model = os.environ.get("OPENROUTER_MODEL", "google/gemini-2.0-flash-001")
        timeout = float(os.environ.get("OPENROUTER_TIMEOUT", 30))
        max_retries = int(os.environ.get("OPENROUTER_MAX_RETRIES", 3))
        working_directory = os.environ.get("WORKING_DIRECTORY", "calculator")
        max_chars = int(os.environ.get("MAX_CHARS", 10000))

        interactive_val = interactive if interactive is not None else os.environ.get("AGENT_INTERACTIVE", "true").lower() == "true"
        verbose_val = verbose if verbose is not None else os.environ.get("AGENT_VERBOSE", "false").lower() == "true"

        return cls(
            api_key=api_key,
            base_url=base_url,
            model=model,
            request_timeout=timeout,
            max_retries=max_retries,
            working_directory=working_directory,
            max_chars=max_chars,
            interactive=interactive_val,
            verbose=verbose_val,
        )
