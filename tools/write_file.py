from pathlib import Path
from core.schemas import ToolResult
from core.sandbox_checks import handle_checks


def replace_in_file(working_directory: str, filepath: str, old_content: str, content: str):
    """
    Replace text within a file.

    Args:
        working_directory: The sandboxed working directory the agent is operating in.
        filepath: The path to the file to modify.
        old_content: The exact text to replace.
        content: The replacement text.

    Returns:
        The updated contents of the file after the replacement has been applied.

    Important:
        - Provide a sufficiently large and unique chunk of text for old_content.
        - Avoid replacing short snippets such as variable names, single lines, or
          common expressions, as they may occur multiple times in the file.
        - Include surrounding context (for example, an entire function, class method,
          or code block) to ensure the correct section is modified.
        - If modifying a large file, prefer several targeted replacements over
          rewriting the entire file.
        - The replacement is performed using exact string matching.

    Notes:
        - All occurrences of old_content will be replaced.
        - If old_content is not found, the file is left unchanged.
        - The entire file is read into memory and rewritten.
    """

    if old_content == "":
        return ToolResult(
            status="error",
            code="empty_old_content",
            error="Argument old_content cannot be a empty string",
            tool_result=None,
            detail=(
                "No target text was provided for replacement. Read the file and locate "
                "the exact code, function, class, or block that should be modified. "
                "Then retry the operation using a unique section of existing file content "
                "as old_content and the desired replacement as content."
            ),
        )

    working_directory = Path(working_directory)

    filepath = Path(working_directory / filepath)

    checks_result = handle_checks(
        ["filepath_exists_check", "is_file_check", "sandbox_check"],
        working_directory=working_directory,
        filepath=filepath,
    )

    if checks_result:
        return checks_result

    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

    except Exception as exc:
        return ToolResult.file_read_error_result(exc=exc)

    occurences = content.count(old_content)

    if occurences == 0:
        return ToolResult(
            status="error",
            code="old_content_not_found",
            error="old_content was not found in the file",
            tool_result=None,
            detail=(
                "The target text does not appear exactly in the current file contents. "
                "Read the file again, verify indentation, spacing, and line endings, then "
                "retry with an exact unique snippet from the file as old_content."
            ),
        )

    if content.count(old_content) > 1:
        return ToolResult(
            status="error",
            code="old_content_not_unique",
            error="old_content appears more than once in the file",
            tool_result=None,
            detail=(
                "The target text matched multiple locations, so the replacement would be "
                "ambiguous. Read the file again and include more surrounding context, such "
                "as the full function, class method, or code block, then retry with an "
                "old_content value that appears exactly once."
            ),
        )

    content = content.replace(old_content, content)

    try:
        with open(filepath, "w+", encoding="utf-8") as f:
            f.write(content)
    except Exception as exc:
        return ToolResult.file_write_error_result(exc)

    return ToolResult(
        status="success",
        code="write_successful",
        error=None,
        tool_result={
            "path": str(filepath.relative_to(working_directory)),
            "replacements": 1,
            "bytes_written": len(content),
        },
        detail="The file was updated successfully.",
    )


def overwrite_file(working_directory: str, filepath: str, content: str):
    """
    Replace the entire contents of an existing file inside the sandboxed working directory.

    Args:
        working_directory: The sandboxed directory the agent is allowed to operate in.
        filepath: The relative path, inside working_directory, of the file to write.
        content: The complete new contents to write to the file.

    Returns:
        A ToolResult describing the outcome. On success, the result includes the
        relative file path and the number of characters written. On failure, the
        result includes a stable error code, a short error message, and recovery
        guidance.

    Important:
        - The requested file path must remain inside working_directory.
        - The file must already exist.
        - The path must refer to a regular file.
        - This tool overwrites the entire file contents.
        - Use replace_in_file for targeted edits to existing content.
        - Use create_file before this tool if the file does not already exist.
        - Because this is a whole-file write, callers should read the file first
          and avoid overwriting unrelated user changes.
    """

    working_directory = Path(working_directory)

    filepath = Path(working_directory / filepath)

    checks_result = handle_checks(
        ["sandbox_check", "filepath_exists_check", "is_file_check"],
        working_directory=working_directory,
        filepath=filepath,
    )

    if checks_result:
        return checks_result

    try:
        with open(filepath, "w+", encoding="utf-8") as f:
            f.write(content)
    except Exception as exc:
        return ToolResult.file_write_error_result(exc)

    return ToolResult(
        status="success",
        code="write_successful",
        error=None,
        tool_result={"path": str(filepath.relative_to(working_directory)), "characters_written": len(content)},
        detail="The file overwritten successfully.",
    )
