from pathlib import Path
from subprocess import run
import os

from core.sandbox_checks import handle_checks
from core.schemas import ToolResult


def run_python_program(working_directory: str, filepath: str, arguments: list[str] = None):
    """
    Execute a Python file within the sandbox and return the process output.

    The target file must exist, reside within the sandboxed working directory,
    and have a '.py' extension. The file is executed in a subprocess using
    the system's Python interpreter. Any supplied arguments are forwarded to
    the script as command-line arguments.

    Args:
        working_directory:
            Root directory used for sandbox validation.

        filepath:
            Relative path to the Python file to execute.

        arguments:
            Optional list of command-line arguments passed to the Python
            script. If omitted, the script is executed without arguments.

    Returns:
        ToolResult:
            A success result containing:

            - stdout: Content written to standard output.
            - stderr: Content written to standard error.
            - returncode: Process exit status.

            Or an error result if validation fails.

    Example:
        filepath = "main.py"
        arguments = ["hello", "world"]

        Executes:

            python3 main.py hello world

    Notes:
        - Only Python files (.py) can be executed.
        - The target file must pass all sandbox and existence checks.
        - A non-zero return code does not cause tool failure; it is returned
          in the ToolResult so the agent can inspect execution errors.
    """

    base = Path(working_directory)

    target = base / Path(filepath)

    checks_result = handle_checks(
        ["sandbox_check", "filepath_exists_check", "is_file_check"],
        working_directory=base,
        filepath=target,
    )

    if checks_result:
        return checks_result

    if not target.suffix == ".py":
        return ToolResult(
            status="error",
            code="not_a_python_file",
            error=f"file path:{filepath} does not refer to a python file",
            tool_result=None,
            detail=(
                "The requested path exists but is not a python file, such as a directory "
                "or special filesystem entry. Read the parent directory, choose a specific "
                "python file inside it if needed, then retry with that file path."
            ),
        )

    arguments = arguments or []

    args = ["python3", str(target)]
    args.extend(arguments)

    result = run(args, capture_output=True, text=True, timeout=120)

    result_dict = {"stdout": result.stdout, "stderr": result.stderr, "returncode": result.returncode}

    return ToolResult(
        status="success",
        code="run_python_successful",
        error=None,
        tool_result=result_dict,
        detail="The run python tool executed successfully.",
    )


