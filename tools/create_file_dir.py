from pathlib import Path

from core.sandbox_checks import handle_checks
from core.schemas import ToolResult


def create_file(working_directory: str, file_path: str, content: str = ""):
    """
    Create a new file inside the sandboxed working directory, optionally with content.

    Args:
        working_directory: The sandboxed directory the agent is allowed to operate in.
        file_path: The relative path, inside working_directory, where the file should
            be created.
        content: Optional initial contents to write into the new file. If omitted or
            empty, an empty file is created.

    Returns:
        A ToolResult describing the outcome. On success, the result includes the
        created file path, created=True, and write metadata when content is provided.
        On failure, the result includes a stable error code, a short error message,
        and recovery guidance.

    Important:
        - The requested file path must remain inside working_directory.
        - The file must not already exist.
        - This tool creates a new file only; it never overwrites an existing file.
        - Parent directories must already exist unless the implementation explicitly
        supports creating them.
        - The file is created using exclusive creation semantics, so existing files
        are not overwritten.
        - Use a write or replace tool to modify files that already exist.
    """
    base = Path(working_directory)

    target = base / Path(file_path)

    check_results = handle_checks(["sandbox_check"], working_directory=base, filepath=target)

    if check_results:
        return check_results

    walked_path = Path("")

    for part in target.parts:
        walked_path = walked_path.joinpath(part)
        if not walked_path.exists():
            if part != target.name:
                return ToolResult(
                    status="error",
                    code="directory_not_found",
                    error=f"directory:{str(walked_path)} in the path:{str(target)} does not exist",
                    tool_result=None,
                    detail=(
                        f"The requested file cannot be created because its  directory:{str(walked_path)} does "
                        "not exist. This tool does not create directories. Read the project file "
                        "list, choose an existing directory, or create the directory with a "
                        "separate directory-creation tool before retrying."
                        f"{target.parts}"
                    ),
                )

    if target.exists():
        return ToolResult(
            status="error",
            code="file_already_exists",
            error="file_path already exists",
            tool_result=None,
            detail=(
                "The requested file cannot be created because a file or directory "
                "already exists at that path. This tool only creates new files and "
                "never overwrites existing paths. If you intended to modify the "
                "existing file, read it first and use a write or replace tool. If "
                "you intended to create a separate file, retry with a path that does "
                "not already exist."
            ),
        )

    try:
        with open(target, "x"):
            pass
    except Exception as exc:
        return ToolResult.generic_exception_result(exc=exc)

    if not content:
        return ToolResult(
            status="success",
            code="file_create_successful",
            error=None,
            tool_result={"path": str(target), "created": True},
            detail=f"File succesfully created at {str(target)}",
        )

    try:
        with open(target, "w") as f:
            f.write(content)
    except Exception as exc:
        return ToolResult.file_write_error_result(exc)

    return ToolResult(
        status="success",
        code="file_create_and_write_successful",
        error=None,
        tool_result={"path": str(target), "created": True, "characters_written": len(content)},
        detail=f"File created successfully at {str(target)} and content wriiten into it.",
    )


def create_directory(working_directory: str, directory_path: str, content: str = ""):
    """
    Create a new file within the sandbox, optionally writing initial content into it.

    The target path must not already exist, must reside within the sandboxed working
    directory, and must have all parent directories already present. The file is created
    using exclusive creation semantics — it will never silently overwrite an existing file.
    To modify an existing file, use the write or replace tool instead.

    Args:
        working_directory:
            Root directory used for sandbox validation.

        file_path:
            Relative path inside working_directory where the new file should be created.

        content:
            Optional string to write into the newly created file. If omitted or empty,
            an empty file is created.

    Returns:
        ToolResult:
            A success result containing:

            - path: Absolute path of the created file.
            - created: True.
            - bytes_written: Number of bytes written (omitted if no content was provided).

            Or an error result if validation fails or the file cannot be created.

    Example:
        file_path = "src/main.c"
        content = "#include <stdio.h>\\n"

        Creates the file at:

            <working_directory>/src/main.c

    Notes:
        - The target path must not already exist; use a write or replace tool for existing files.
        - Parent directories must already exist; use the create directory tool to create them first.
        - The target path must remain inside working_directory.
        - A non-fatal OS error (e.g. disk full) is returned as a ToolResult error, not raised.
    """
    base = Path(working_directory)

    target = base / Path(directory_path)

    check_results = handle_checks(["sandbox_check"], working_directory=base, filepath=target)

    if check_results:
        return check_results

    try:
        target.mkdir(parents=True, exist_ok=True)
    except PermissionError:
        return ToolResult(
            status="error",
            code="permission_denied",
            error="Insufficient permissions to create directory",
            tool_result=None,
            detail=(
                f"Could not create directory at '{target}' due to a permission error. "
                "Try a path within a directory you have write access to."
            ),
        )
    except FileExistsError:
        return ToolResult(
            status="error",
            code="path_exists_as_file",
            error="A file already exists at the requested path",
            tool_result=None,
            detail=(
                f"'{target}' already exists as a file, not a directory. "
                "Choose a different path or remove the existing file first."
            ),
        )
    except OSError as e:
        return ToolResult(
            status="error",
            code="os_error",
            error=f"OS error during directory creation: {e.strerror}",
            tool_result=None,
            detail=(
                f"An unexpected OS error occurred while creating '{target}': {e}. "
                "Check that the path is valid and the filesystem is accessible."
            ),
        )

    return ToolResult(
        status="success",
        code="directory_created",
        error=None,
        tool_result={"path": str(target), "created": True},
        detail=f"Directory '{target}' created successfully.",
    )
