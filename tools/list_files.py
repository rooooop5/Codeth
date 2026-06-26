from pathlib import Path
from core.sandbox_checks import handle_checks
from core.schemas import ToolResult

def get_files_info(dirpath: Path, filenames: list[str]) -> list:
    contents = []

    for file in filenames:
        file = dirpath / Path(file)

        if file.is_symlink():
            contents.append(
                {
                    "name": file.name,
                    "path": str(file),
                    "type": "symlink",
                    "size": "<not_determined>",
                    "children": "<not_determined>",
                },
            )
        elif file.is_file():
            contents.append(
                {
                    "name": file.name,
                    "path": str(file),
                    "type": "file",
                    "size": file.stat().st_size,
                    "children": None,
                },
            )
    return contents


def get_directories_info(dirpath: Path, dirnames: list[str]) -> list:
    contents = []

    for dir in dirnames:
        dir = dirpath / Path(dir)

        contents.append(
            {
                "name": dir.name,
                "path": str(dir),
                "type": "directory",
                "size": dir.stat().st_size,
                "children": {
                    "files": sum(1 for item in dir.iterdir() if item.is_file()),
                    "directories": sum(1 for item in dir.iterdir() if item.is_dir()),
                },
            },
        )

    return contents


def list_files(working_directory: str, directory: str = None):
    """
    List the contents of a directory within a sandboxed working directory.

    Args:
        working_directory:
            The root directory that defines the sandbox boundary. All
            requested paths must be contained within this directory.

        directory:
            A path relative to the working directory. If provided and it
            refers to a directory, the contents of that directory are listed.
            If omitted, the contents of the working directory are listed.

    Returns:
        A list of dictionaries describing the files, directories contained in the target directory.

        If list is empty i.e [], means that the directory is empty.

        Each entry contains:
            - name: The name of the filesystem entry.
            - path: The path relative to the working directory.
            - type: One of "file", "directory", or "symlink".
            - size: The file size in bytes for files and directories, otherwise "<not_determined>" for symlinks.
            - children: For directories, the number of immediate files and
              subdirectories, None for files, "<not_determined>" for symlinks.

        If the working directory or requested directory does not exist, or
        the requested path resolves outside the working directory, an error
        message is returned instead.
    """
    base = Path(working_directory)

    target = base / Path(directory) if directory else base

    checks_result = handle_checks(["sandbox_check", "filepath_exists_check"], working_directory=base, filepath=target)

    if checks_result:
        return checks_result

    contents = []

    for dirpath, dirnames, filenames in target.walk():
        directories = get_directories_info(dirpath, dirnames)
        files = get_files_info(dirpath, filenames)
        break

    contents.extend(directories)
    contents.extend(files)

    return ToolResult(
        status="success",
        code="list_files_successful",
        error=None,
        tool_result=contents,
        detail="Directory info got successfully.",
    )


def get_directory_tree(working_directory: str, directory: str, levels: int | None = None):
    """
    Return a recursive directory tree for a sandboxed directory.

    Args:
        working_directory: The sandboxed directory the agent is allowed to inspect.
        directory: The directory path to inspect. This should be a relative path
            inside working_directory.
        levels: Optional maximum recursion depth. If None, the tree may recurse
            through all nested directories.

    Returns:
        A ToolResult describing the outcome. On success, tool_result contains the
        sandbox-relative directory path and a nested tree. Each tree entry includes
        its type ("directory" or "file"). Directory entries include a children
        dictionary, while file entries use children=None.

    Important:
        - directory must be relative to working_directory.
        - directory must resolve inside the sandboxed working directory.
        - This tool inspects directories only; use file-reading tools for file
          contents.
        - Large directory trees can produce large results, so callers should pass
          levels when only a shallow view is needed.
        - Symlink handling, ignore rules, sorting, and traversal limits depend on
          the implementation of the tree helper.
    """

    if directory == "." or directory == "":
        directory = working_directory

    base = Path(working_directory)

    target = Path(directory)

    checks_result = handle_checks(["is_absolute_check", "sandbox_check"], working_directory=base, filepath=target)

    if checks_result:
        return checks_result

    return ToolResult(
        status="success",
        code="directory_tree_successful",
        error=None,
        tool_result={
            "path": str(target),
            "tree": tree(directory, levels),
        },
        detail="Directory tree read successfully.",
    )


def tree(parent, levels, depth=0, data={}):

    parent = Path(parent)

    if levels:
        if not parent.is_dir() or depth >= levels:
            return {}
    else:
        if not parent.is_dir():
            return {}

    for children in parent.iterdir():
        child_str = str(children.relative_to(parent))
        data[child_str] = {
            "type": "directory" if children.is_dir() else "file",
            "children": {} if children.is_dir() else None,
        }
        tree(children, levels, depth + 1, data[child_str]["children"])

    return data
