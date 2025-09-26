from os import path
import subprocess

def run_python_file(working_directory, file_path, args=[]):
    # Convert paths to absolute paths for security check
    abs_work = path.abspath(working_directory)
    abs_file_path = path.abspath(path.join(working_directory, file_path))
    
    # If the file_path is outside the working directory, return a string with an error:
    if path.commonpath([abs_file_path, abs_work]) != abs_work:
        return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'
    
    # If the file_path doesn't exist, return an error string:
    if not path.exists(abs_file_path):
        return f'Error: File "{file_path}" not found.'
    
    # If the file doesn't end with ".py", return an error string:
    if not file_path.endswith(".py"):
        return f'Error: "{file_path}" is not a Python file.'
    
    try:
        # Use subprocess.run to execute the Python file
        cmd = ["python", abs_file_path] + args
        completed_process = subprocess.run(
            cmd,
            cwd=abs_work,
            timeout=30,
            capture_output=True,
            text=True
        )
        
        result = []
        if completed_process.stdout:
            result.append(f"STDOUT:\n{completed_process.stdout}")
        
        if completed_process.stderr:
            result.append(f"STDERR:\n{completed_process.stderr}")
        
        # Add exit code if non-zero
        if completed_process.returncode != 0:
            result.append(f"Process exited with code {completed_process.returncode}")
        
        if result:
            return "\n".join(result)
        else:
            return "No output produced."
            
    except Exception as e:
        return f"Error: executing Python file: {e}"


schema_run_python_file = {
    "type": "function",
    "function": {
        "name": "run_python_file",
        "description": "Executes a Python file with optional command line arguments, constrained to the working directory.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "The path to the Python file to execute, relative to the working directory. Must end with .py"
                },
                "args": {
                    "type": "array",
                    "items": {
                        "type": "string"
                    },
                    "description": "Optional command line arguments to pass to the Python script."
                }
            },
            "required": ["file_path"]
        }
    }
}