import json
import logging
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .config import AgentConfig
from .client import OpenRouterClient

from functions.get_files_info import schema_get_files_info, get_files_info
from functions.get_file_content import schema_get_file_content, get_file_content
from functions.write_file import schema_write_file, write_file
from functions.run_python_file import schema_run_python_file, run_python_file

logger = logging.getLogger(__name__)

FUNCTION_MAP = {
    "get_files_info": get_files_info,
    "get_file_content": lambda **kwargs: get_file_content(
        kwargs.pop("working_directory"),
        kwargs.pop("file_path"),
        max_chars=kwargs.pop("max_chars"),
    ),
    "write_file": write_file,
    "run_python_file": run_python_file,
}

FUNCTION_SCHEMAS = [
    schema_get_files_info,
    schema_get_file_content,
    schema_write_file,
    schema_run_python_file,
]

DEFAULT_SYSTEM_PROMPT = """
You are a helpful AI coding agent. You can use function calls to gather information and perform actions, then provide helpful explanations.

Available functions:
- get_files_info: List files and directories  
- get_file_content: Read file contents
- write_file: Write content to files
- run_python_file: Execute Python files

When a user asks a question:
1. Use functions to gather any needed information
2. After getting the information, provide a helpful text response explaining what you found

Examples:
- "explain how the calculator works" -> use get_file_content to read relevant files, then explain
- "run tests.py" -> call run_python_file, then explain the results
- "what files are in root" -> call get_files_info, then describe what's there

Search for files if you need to find or investigate something.

All paths should be relative to the working directory.
"""


class AgentSession:
    def __init__(
        self,
        config: AgentConfig,
        client: OpenRouterClient,
        *,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    ) -> None:
        self.config = config
        self.client = client
        self.messages: List[Dict[str, Any]] = [{"role": "system", "content": system_prompt}]

    def append_user_message(self, content: str) -> None:
        self.messages.append({"role": "user", "content": content})

    def _call_function(self, tool_call: Dict[str, Any]) -> Dict[str, Any]:
        function_name = tool_call["function"]["name"]
        function_args = json.loads(tool_call["function"].get("arguments", "{}"))

        if self.config.verbose:
            print(f"Calling function: {function_name}({function_args})")
        else:
            print(f" - Calling function: {function_name}")

        logger.info("Calling function", extra={"function_name": function_name, "function_args": function_args})

        fn = FUNCTION_MAP.get(function_name)
        if fn is None:
            error = {"error": f"Unknown function: {function_name}"}
            logger.error(error["error"])
            return error

        function_args["working_directory"] = self.config.working_directory
        if function_name == "get_file_content":
            function_args["max_chars"] = self.config.max_chars

        try:
            result = fn(**function_args)
            logger.debug("Function result", extra={"function_name": function_name})
            return {"result": result}
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception("Function call failed", extra={"function_name": function_name})
            return {"error": f"Error calling {function_name}: {exc}"}

    def run_turn(self, *, max_iterations: int = 20,) -> Tuple[Optional[str], Optional[Dict[str, Any]]]:
        for iteration in range(max_iterations):
            logger.debug("Iteration %s", iteration + 1)
            response_json = self.client.generate_content(
                self.messages,
                tools=FUNCTION_SCHEMAS,
            )

            choices = response_json.get("choices") or []
            if not choices:
                logger.warning("No choices returned from OpenRouter")
                return None, response_json.get("usage")

            message = choices[0]["message"]
            self.messages.append(message)

            tool_calls = message.get("tool_calls") or []
            if tool_calls:
                for tool_call in tool_calls:
                    function_result = self._call_function(tool_call)
                    tool_response = {
                        "tool_call_id": tool_call.get("id"),
                        "role": "tool",
                        "name": tool_call["function"]["name"],
                        "content": json.dumps(function_result),
                    }
                    self.messages.append(tool_response)
                continue

            content = message.get("content")
            if content:
                logger.debug("LLM returned final content")
                return content, response_json.get("usage")

            logger.info("No content yet, continuing loop")

        logger.error("Maximum iterations reached without final response")
        return None, None

    def conversation_loop(self, initial_input: Optional[str] = None) -> None:
        if initial_input:
            self.append_user_message(initial_input)
            content, _ = self.run_turn()
            if content:
                print("Final response:")
                print(content)

        if not self.config.interactive:
            return

        print("=" * 50)
        print("Interactive mode (type 'quit' to exit):")

        while True:
            try:
                user_input = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                break

                
            if user_input.lower() in {"quit", "exit", "q"}:
                break
            if not user_input:
                continue

            print()
            self.append_user_message(user_input)
            content, _ = self.run_turn()
            if content:
                print("Response:")
                print(content)
