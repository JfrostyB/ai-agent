import os
import config
import subprocess
import sys
from google.genai import types

def get_files_info(working_directory, directory="."):
    combined = os.path.join(working_directory, directory)
    full_path = os.path.abspath(combined)
    working_directory_abs = os.path.abspath(working_directory)

    if not (full_path == working_directory_abs or full_path.startswith(working_directory_abs + os.sep)):
        return f'Error: Cannot list "{directory}" as it is outside the permitted working directory'

    if not os.path.isdir(full_path):
        return f'Error: "{directory}" is not a directory'
    
    try:  
        lines = []
        with os.scandir(full_path) as entries:
            for entry in sorted(entries, key=lambda e: e.name):
                name = entry.name
                size = entry.stat().st_size
                is_dir = entry.is_dir()
                line = f"- {name}: file_size={size} bytes, is_dir={is_dir}"
                lines.append(line)
        result = "\n".join(lines)
        return result
    except Exception as e:
        return f"Error: {str(e)}"

def get_file_content(working_directory, file_path):
    combined = os.path.join(working_directory, file_path)
    full_path = os.path.abspath(combined)
    working_directory_abs = os.path.abspath(working_directory)

    if not (full_path == working_directory_abs or full_path.startswith(working_directory_abs + os.sep)):
        return f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'
    
    if not os.path.isfile(full_path):
        return f'Error: File not found or is not a regular file: "{file_path}"'
    try:
        with open(full_path, "r") as f:
            file_content_string = f.read(config.MAX_CHARS)
            final_content = file_content_string
    
        if os.path.getsize(full_path) > config.MAX_CHARS:
            final_content = final_content + f"[...File {file_path} truncated at {config.MAX_CHARS} characters]"
    
        return final_content
    except Exception as e:
        return f"Error: {str(e)}"

def write_file(working_directory, file_path, content):
    combined = os.path.join(working_directory, file_path)
    full_path = os.path.abspath(combined)
    working_directory_abs = os.path.abspath(working_directory)

    if not (full_path == working_directory_abs or full_path.startswith(working_directory_abs + os.sep)):
        return f'Error: Cannot write to "{file_path}" as it is outside the permitted working directory'
    
    try:
        directory_to_create = os.path.dirname(full_path)
        os.makedirs(directory_to_create, exist_ok=True)

        with open(full_path, "w") as f:
            f.write(content)
        
        return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    except Exception as e:
        return f"Error: {str(e)}"

def run_python_file(working_directory, file_path, args=[]):
    combined = os.path.join(working_directory, file_path)
    full_path = os.path.abspath(combined)
    working_directory_abs = os.path.abspath(working_directory)

    if not(full_path.startswith(working_directory_abs + os.sep)):
      return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'

    if not os.path.isfile(full_path):
        return f'Error: File "{file_path}" not found.'

    if not full_path.lower().endswith(".py"):
        return f'Error: "{file_path}" is not a Python file.'
    
    try:
        command = [sys.executable, full_path] + args
        result = subprocess.run(command, capture_output=True, timeout=30, cwd=working_directory_abs)
        stdout = result.stdout.decode("utf-8")
        stderr = result.stderr.decode("utf-8")
        output = f"STDOUT: {stdout}\nSTDERR:{stderr}"
        if result.returncode != 0:
            output += f"\nProcess exited with code {result.returncode}"
        if not stdout and not stderr:
            output = "No output produced"
        return output
    except Exception as e:
        return f"Error: executing Python file: {e}"

schema_get_files_info = types.FunctionDeclaration(
    name="get_files_info",
    description="Lists files in the specified directory along with their sizes, constrained to the working directory.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "directory": types.Schema(
                type=types.Type.STRING,
                description="The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself.",
            ),
        },
    ),
)

schema_get_file_content = types.FunctionDeclaration(
    name="get_file_content",
    description="Return the contents of a single file",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="the path to the file, relative to the working directory.",
            ),
        },
    ),
)

schema_write_file = types.FunctionDeclaration(
    name="write_file",
    description="Writes or overwrites a file at the specified path with the provided content.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="the path to the file, relative to the working directory.",
            ),
            "content": types.Schema(
                type=types.Type.STRING,
                description="The text content to write into the file",
            ),
        },
    ),
)

schema_run_python_file = types.FunctionDeclaration(
    name="run_python_file",
    description="Executes a Python file at the specified path with optional command-line arguments.",
    parameters=types.Schema(
        type=types.Type.OBJECT,
        properties={
            "file_path": types.Schema(
                type=types.Type.STRING,
                description="the path to the file, relative to the working directory.",
            ),
            "args": types.Schema(
                type=types.Type.ARRAY,
                items=types.Schema(type=types.Type.STRING),
                description="Optional list of command-line arguments to provide to the script.",
            ),
        },
    ),
)