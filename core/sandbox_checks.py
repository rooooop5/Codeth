from pathlib import Path
from core.schemas import ToolResult
from typing import Literal

Checks = Literal["sandbox_check", "filepath_exists_check", "is_file_check", "is_absolute_check"]


def is_sandboxed(base: Path | str, target: Path | str):
    base = Path(base).resolve()

    target = Path(target).resolve()

    if target.is_relative_to(base):
        return True

    return False


def is_absolute_check(**kwargs):
    filepath: Path = kwargs["filepath"]
    if filepath.is_absolute():
        return ToolResult.absolute_filepath_result(filepath)


def sandbox_check(**kwargs):
    working_directory = kwargs["working_directory"]
    filepath = kwargs["filepath"]
    if not is_sandboxed(working_directory, filepath):
        return ToolResult.outside_sandbox_result(working_directory, filepath)
    return None


def filepath_exists_check(**kwargs):
    working_directory = kwargs["working_directory"]
    filepath = kwargs["filepath"]
    if not filepath.exists():
        return ToolResult.file_not_found_result(working_directory=working_directory, filepath=filepath)
    return None


def is_file_check(**kwargs):
    filepath = kwargs["filepath"]
    if not filepath.is_file():
        return ToolResult.is_not_file_result(filepath)
    return None


checks_mapping = {
    "sandbox_check": sandbox_check,
    "filepath_exists_check": filepath_exists_check,
    "is_file_check": is_file_check,
    "is_absolute_check": is_absolute_check,
}


def handle_checks(checks: list[Checks], **kwargs):
    for check in checks:
        function = checks_mapping.get(check)
        if not function:
            return None
        result = function(**kwargs)

        if result:
            return result

    return None
