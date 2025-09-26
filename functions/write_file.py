
from os import path
import os

def write_file(working_directory, file_path, content):
    abs_work = path.abspath(working_directory)
    abs_file_path = path.abspath(path.join(working_directory, file_path))
    
    # If the file_path is outside of the working_directory, return a string with an error:
    if path.commonpath([abs_file_path, abs_work]) != abs_work:
        return f'Error: Cannot write "{file_path}" as it is outside the permitted working directory'
    
    # If the file_path doesn't exist, create it. As always, if there are errors, return a string representing the error, prefixed with "Error:".
    try:
        file_dir = path.dirname(abs_file_path)
        if file_dir and not path.exists(file_dir):
            os.makedirs(file_dir)
        
        # Overwrite the contents of the file with the content argument.
        with open(abs_file_path, 'w') as f:
            f.write(content)
        
        return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    except Exception as e:
        return f'Error: Unable to write file: {e}'


schema_write_file = {
    "type": "function",
    "function": {
        "name": "write_file",
        "description": "Writes content to a file, creating it if it doesn't exist. Creates directories as needed, constrained to the working directory.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "The path to the file to write, relative to the working directory."
                },
                "content": {
                    "type": "string",
                    "description": "The content to write to the file."
                }
            },
            "required": ["file_path", "content"]
        }
    }
}