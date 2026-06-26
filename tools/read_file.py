import sys
from pathlib import Path
from core.sandbox_checks import handle_checks
from core.schemas import ToolResult

MAX_CHARS = 10000


def get_file_content(working_directory: str, filepath: str, offset: int = 0, limit: int = 10000):
    """
    Read the contents of a file within a sandboxed working directory.

    Args:
        working_directory:
            The root directory that defines the sandbox boundary. The
            requested file must resolve within this directory.

        filepath:
            The path to the file, relative to the working directory.

        offset:
            The starting character position from which content should be
            returned. Defaults to 0.

        limit:
            The maximum number of characters to return. If the requested
            limit exceeds the configured MAX_CHARS value, it is reduced
            to MAX_CHARS.

    Returns:
        A dictionary containing:

            - file: The absolute path to the file.
            - content: The requested portion of the file's contents.
            - offset: The starting character position used.
            - limit: The maximum number of characters returned.
            - content_length: The number of characters actually returned.
            - total_file_content_length: The total number of characters
              in the file.
            - has_more: Whether additional content remains after the
              returned portion.
            - info: Additional information about truncation, if applicable.

        Returns an error message string if:
            - the file is outside the working directory,
            - the file does not exist,
            - the path is not a file,
            - or an exception occurs while reading the file.
    """
    base = Path(working_directory).resolve()

    target = Path(base / filepath).resolve()

    checks_result = handle_checks(
        ["sandbox_check", "filepath_exists_check", "is_file_check"],
        working_directory=working_directory,
        filepath=target,
    )

    if checks_result:
        return checks_result

    try:
        with open(target, "r") as f:
            total_content = f.read()
    except Exception as exc:
        return ToolResult.file_read_error_result(exc=exc)

    truncated = False

    if limit > MAX_CHARS:
        limit = MAX_CHARS
        truncated = True

    content = total_content[offset : offset + limit]

    has_more = (offset + limit) < len(total_content)

    return ToolResult(
        status="success",
        code="read_successful",
        error=None,
        tool_result={
            "file": str(target),
            "content": content,
            "offset": offset,
            "limit": limit,
            "content_length": len(content),
            "total_file_content_length": len(total_content),
            "has_more": has_more,
        },
        detail="file content truncated at 10,0000 characters" if truncated else None,
    )