import os
import sys
import requests
import json
from dotenv import load_dotenv
from functions.get_files_info import schema_get_files_info, get_files_info
from functions.get_file_content import schema_get_file_content, get_file_content
from functions.write_file import schema_write_file, write_file
from functions.run_python_file import schema_run_python_file, run_python_file

# Function mapping for cleaner dispatch
FUNCTION_MAP = {
    "get_files_info": get_files_info,
    "get_file_content": get_file_content,
    "write_file": write_file,
    "run_python_file": run_python_file
}

def call_function(function_call_part, verbose=False):
    """
    Handle calling one of our four functions.
    function_call_part should have .name and .args properties (OpenRouter format)
    Returns a dictionary with the result or error.
    """
    function_name = function_call_part["function"]["name"]
    function_args = json.loads(function_call_part["function"]["arguments"])
    
    if verbose:
        print(f"Calling function: {function_name}({function_args})")
    else:
        print(f" - Calling function: {function_name}")
    
    # Check if function exists
    if function_name not in FUNCTION_MAP:
        return {
            "error": f"Unknown function: {function_name}"
        }
    
    # Add working directory to function arguments
    function_args["working_directory"] = "calculator"
    
    # Call the function
    try:
        function_result = FUNCTION_MAP[function_name](**function_args)
        return {
            "result": function_result
        }
    except Exception as e:
        return {
            "error": f"Error calling {function_name}: {str(e)}"
        }

# Load environment variables
load_dotenv()
api_key = os.environ.get("API_KEY")

if not api_key:
    raise ValueError("API_KEY not found in .env")
url = "https://openrouter.ai/api/v1/chat/completions"
headers = {
    "Authorization": f"Bearer {api_key}",
    "HTTP-Referer": "http://localhost",
    "X-Title": "bootdev-llm-test"
}

# Get initial prompt from CLI args or start interactive mode
initial_prompt = None
if len(sys.argv) >= 2:
    initial_prompt = sys.argv[1]

# INPUT
system_prompt = """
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

messages = [
    {"role": "system", "content": system_prompt}
]

data = {
    "model": "google/gemini-2.0-flash-001",  # swap for any OpenRouter model
    "messages": messages,
    "tools": [schema_get_files_info, schema_get_file_content, schema_write_file, schema_run_python_file],
    "tool_choice": "auto"
}



def handle_conversation_turn(user_input, verbose=False):
    # handles turn by turn
    messages.append({"role": "user", "content": user_input})
    
    max_iterations = 20
    
    for iteration in range(max_iterations):
        try:
            # Send request with current messages 
            data["messages"] = messages
            response = requests.post(url, headers=headers, json=data)
            res_json = response.json()
            
            if "error" in res_json:
                print(f"Error: {res_json['error']}")
                return False
            
            message = res_json["choices"][0]["message"]
            
            # Add the assistant's response to messages
            messages.append(message)

            # Using function calls?
            if "tool_calls" in message and message["tool_calls"]:
                tool_responses = []                
                for tool_call in message["tool_calls"]:
                    # using the abstraction for the tools it wants to use
                    function_call_result = call_function(tool_call, verbose=verbose)
                    
                    # Create the response from tool
                    tool_response = {
                        "tool_call_id": tool_call["id"],
                        "role": "tool",
                        "name": tool_call["function"]["name"],
                        "content": json.dumps(function_call_result)
                    }
                    tool_responses.append(tool_response)
                    
                    # Print results only in verbose mode or if there's an error
                    # Prints function, arguments and results of the tool call (whole file)
                    if "error" in function_call_result:
                        print(f"Error: {function_call_result['error']}")
                    elif "result" in function_call_result and verbose:
                        print(f"-> {function_call_result}")
                        print(f"{function_call_result['result']}")
                
                # Add all tool responses to messages
                messages.extend(tool_responses)
                
            elif message.get("content"):
                # End current turn when text response (not function call)
                print("Final response:")
                print(message["content"])
                
                if verbose:
                    print(f"Tokens used: {res_json['usage']['prompt_tokens']}")
                    print(f"Response tokens: {res_json['usage']['completion_tokens']}")
                return True
            else:
                print("No response generated.")
                return False
                
        except Exception as e:
            print(f"Error in iteration {iteration + 1}: {e}")
            return False
    
    if iteration == max_iterations - 1:
        print("Maximum iterations reached.")
        return False

verbose = "--verbose" in sys.argv
# Handle initial prompt if provided
if initial_prompt:
    if verbose:
        print(f"User prompt: {initial_prompt}")
    handle_conversation_turn(initial_prompt, verbose)
    
    # Check if we should start interactive mode
    if sys.argv[-1] != "--no-interactive":
        print("="*50)
        print("Interactive mode (type 'quit' to exit):")
        
        # Shows follow up prompt for user and handles exit
        while True:
            try:
                follow_up = input("\nYou: ").strip()
                if follow_up.lower() in ['quit', 'exit', 'q']:
                    break
                if follow_up:
                    print()
                    handle_conversation_turn(follow_up, verbose)
            except KeyboardInterrupt:
                break
            except EOFError:
                break
else:
    while True:
        try:
            user_input = input("\nYou: ").strip()
            if user_input.lower() in ['quit', 'exit', 'q']:
                break
            if user_input:
                print()
                handle_conversation_turn(user_input, verbose)
        except KeyboardInterrupt:
            break
        except EOFError:
            break

