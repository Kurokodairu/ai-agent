from os import path
from os import listdir

def get_files_info(working_directory, directory="."):
    dir_path = path.join(working_directory, directory)

    abs_dir = path.abspath(dir_path)
    abs_work = path.abspath(working_directory)
    if path.commonpath([abs_dir, abs_work]) != abs_work:
        return f'Error: Cannot list "{directory}" as it is outside the permitted working directory'
    
    # if directory not a directory
    if not path.isdir(abs_dir):
        return f'Error: "{directory}" is not a directory'
    
    #Build and return a string representing the contents of the directory. It should use this format:
    # - README.md: file_size=1032 bytes, is_dir=False
    # - src: file_size=128 bytes, is_dir=True
    # - package.json: file_size=1234 bytes, is_dir=False
    
    try:
        entries = sorted(listdir(abs_dir))
    except OSError as e:
        return f'Error: Unable to access directory: {e}'

    lines = []
    for entry in entries:
        full_path = path.join(abs_dir, entry)
        is_dir = path.isdir(full_path)
        try:
            size = path.getsize(full_path)
        except OSError:
            size = 0
        lines.append(f' - {entry}: file_size={size} bytes, is_dir={is_dir}')

    return "\n".join(lines) if lines else "(empty directory)"


schema_get_files_info = {
    "type": "function",
    "function": {
        "name": "get_files_info",
        "description": "Lists files in the specified directory along with their sizes, constrained to the working directory.",
        "parameters": {
            "type": "object",
            "properties": {
                "directory": {
                    "type": "string",
                    "description": "The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself."
                }
            }
        }
    }
}