from os import path

MAX_CHARS = 10000

def get_file_content(working_directory, file_path):
    abs_work = path.abspath(working_directory)
    abs_file_path = path.abspath(path.join(working_directory, file_path))
    if path.commonpath([abs_file_path, abs_work]) != abs_work:
        return f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'
    if not path.isfile(abs_file_path):
        return f'Error: "{file_path}" is not a file'
    try:
        with open(abs_file_path, 'r') as f:
            return f.read(MAX_CHARS)
    except Exception as e:
        return f'Error: Unable to read file: {e}'


schema_get_file_content = {
    "type": "function",
    "function": {
        "name": "get_file_content",
        "description": "Reads and returns the content of a file, constrained to the working directory.",
        "parameters": {
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "The path to the file to read, relative to the working directory."
                }
            },
            "required": ["file_path"]
        }
    }
}