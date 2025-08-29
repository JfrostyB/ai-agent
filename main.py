import os
from dotenv import load_dotenv
from google import genai
import sys
from google.genai import types
from config import MAX_ITERATION
from functions.get_files_info import (
    schema_get_files_info,
    schema_get_file_content,
    schema_write_file,
    schema_run_python_file,
    get_files_info,
    get_file_content,
    write_file,
    run_python_file
)

load_dotenv()
api_key = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

def call_function(function_call_part, verbose=False):
    if verbose is True:
        print(f"Calling function: {function_call_part.name}({function_call_part.args})")
    else:
        print(f" - Calling function: {function_call_part.name}")
    
    function_map = {
        "get_files_info": get_files_info,
        "get_file_content": get_file_content,
        "write_file": write_file,
        "run_python_file": run_python_file
    }

    function_name = function_call_part.name

    if function_name in function_map:
        actual_function = function_map[function_name]
        args = function_call_part.args
        args["working_directory"] = "./calculator"
        function_result = actual_function(**args)
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_name,
                    response={"result": function_result},
                )
            ],
        )
    else:
        return types.Content(
            role="tool",
            parts=[
                types.Part.from_function_response(
                    name=function_name,
                    response={"error": f"Unknown function: {function_name}"},
                )
            ],
        )

def main():
    print("Hello from ai-agent!")
    if len(sys.argv) < 2:
        print("Error: No prompt provided")
        sys.exit(1)
    
    user_prompt = sys.argv[1]
    verbose = "--verbose" in sys.argv

    available_functions = types.Tool(
        function_declarations=[schema_get_files_info, schema_get_file_content, schema_write_file, schema_run_python_file]
    )

    system_prompt = """
    You are an AI assistant designed to help developers fix bugs in code. You have access to a set of tools to read files, write files, and run Python code.
    When I ask you to fix a bug, you should:
    1. Understand the problem by looking at the provided error messages or descriptions.
    2. If necessary, use the 'get_files_info' tool to inspect the project structure.
    3. Use the 'get_file_content' tool to read the relevant code files.
    4. Formulate a plan to fix the bug.
    5. Use the 'write_file' tool to apply the fix to the relevant file(s).
    6. Use the 'run_python_file' tool to verify the fix, if possible.
    7. Confirm the bug is resolved.

    If you are asked to fix a specific calculation error (e.g., "3 + 7 * 2 shouldn't be 20"), your goal is to modify the code responsible for that calculation so that it produces the correct result. You should not simply provide the correct result.

    When you use the 'write_file' tool, provide the complete, corrected content of the file. Do not provide a diff or a partial update.
    """
    
    messages = [
        types.Content(role="user", parts=[types.Part(text=user_prompt)]),
    ]

    config = types.GenerateContentConfig(
        tools=[available_functions],
        system_instruction=system_prompt
    )

    for i in range(MAX_ITERATION):
        try:        
            response = client.models.generate_content(
                model='gemini-2.0-flash-001', 
                contents=messages,
                config=config,
            )

            for candidate in response.candidates:
                messages.append(candidate.content)


            function_calls = getattr(response, "function_calls", [])
            if function_calls:
                for function_call_part in function_calls:
                    function_call_result = call_function(function_call_part, verbose)
                    if not function_call_result.parts[0].function_response.response:
                        raise Exception("Function call result missing expected response")
                    result_content = types.Content(role="user", parts=function_call_result.parts)
                    messages.append(result_content)
                    if verbose:
                        print(f"-> {function_call_result.parts[0].function_response.response}")   
            elif getattr(response, "text", None):
                print(response.text)
                break

        except Exception as e:
            print(f"Error during conversation loop: {e}")
            break
if __name__ == "__main__":
    main()
