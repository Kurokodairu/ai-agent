import json
import logging
from typing import Any, Dict, Iterable, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .config import AgentConfig

logger = logging.getLogger(__name__)


class OpenRouterClient:
    def __init__(self, config: AgentConfig) -> None:
        self._config = config
        self._session = requests.Session()

        retry_strategy = Retry(
            total=config.max_retries,
            backoff_factor=1.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("POST",),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self._session.mount("https://", adapter)
        self._session.mount("http://", adapter)

        self._headers = {
            "Authorization": f"Bearer {config.api_key}",
            "HTTP-Referer": "http://localhost",
            "X-Title": "ai-agent",
        }

    def generate_content(self, messages: Iterable[Dict[str, Any]], *, tools: Optional[Iterable[Dict[str, Any]]] = None, tool_choice: str = "auto",) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "model": self._config.model,
            "messages": list(messages),
            "tool_choice": tool_choice,
        }
        if tools:
            payload["tools"] = list(tools)

        logger.debug("Sending request to OpenRouter", extra={"payload_preview": json.dumps(payload)[:200]})

        response = self._session.post(
            self._config.base_url,
            headers=self._headers,
            json=payload,
            timeout=self._config.request_timeout,
        )

        if response.status_code >= 400:
            logger.error("OpenRouter error", extra={"status": response.status_code, "body": response.text})
            response.raise_for_status()

        return response.json()
