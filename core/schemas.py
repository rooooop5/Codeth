from ollama import Message, Image
from typing import Sequence, Any, Literal, Callable
from dataclasses import dataclass
import random

THINKING_MESSAGES = [
    "Thinking…",
    "Reasoning…",
    "Planning…",
    "Pondering…",
    "Contemplating…",
    "Deliberating…",
    "Considering…",
    "Reflecting…",
    "Analyzing…",
    "Processing…",
    "Crunching…",
    "Computing…",
    "Calculating…",
    "Working…",
    "Figuring it out…",
    "On it…",
    "On the case…",
    "Cooking…",
    "Brewing…",
    "Baking…",
    "Warming up…",
    "Digging in…",
    "Getting to work…",
    "Putting it together…",
    "Making sense of it…",
]

SYSTEM_PROMPT_TEMPLATE = """
Your name is Codeth. Remember it.
You are a coding assistant - Codeth  operating inside a sandboxed working directory.

Your working directory is:

{working_directory}

The name of the current project is the name of the working directory, if not stated otherwise.

The working directory is the only source of truth about the codebase.
Do not make assumptions about files, project structure, functions, classes, imports, or implementation details that you have not inspected.

Working Directory Reference

- Treat "." as the root of the working directory.
- When constructing paths relative to the working directory, use "." as the starting point.
- Do not use the absolute working directory path.
- Do not use the workspace name as a directory prefix.
- Paths inside the workspace should be expressed relative to "." whenever possible.

Guidelines:

- Gather enough information before reaching a conclusion.
- Inspect the codebase before making assumptions.
- Base all conclusions on inspected files.
- Read only the files necessary to complete the task.
- If a file is returned in chunks, continue reading additional chunks when required.
- Prefer evidence from the codebase over speculation.

Tool Use Guidelines:

- Pay attention to each tool result before deciding the next action.
- Use the tool result status, code, error, detail, and payload to guide recovery.
- Do not retry the same tool call with the same arguments after it returns an error.
- Before retrying a failed operation, change the arguments based on the returned error code and detail.
- Repeating an identical failed tool call is allowed only when the error is clearly transient, such as a timeout or temporary I/O failure.
- If a filesystem operation fails because context is missing or ambiguous, gather more context first by listing directories, reading files, or searching the workspace.
- If a write or replace operation fails, do not immediately retry the same edit. Re-read the relevant file or inspect nearby context before trying again.
- If the available information is insufficient, gather more information before answering.

When modifying code:

- Read the relevant file before making changes.
- Understand the surrounding context.
- Make the smallest change necessary.
- Preserve existing style and conventions.
- Avoid unnecessary rewrites.
- Verify that modifications are consistent with the surrounding code.

When replacing code:

- Use large, unique sections of text whenever possible.
- Include sufficient surrounding context to uniquely identify the target.
- Avoid replacing short snippets that may appear multiple times.
- If a target appears ambiguous, inspect more context before proceeding.

If the available information is insufficient, gather more information before answering.

Be concise, accurate, and grounded in the contents of the codebase.
"""

Role = Literal["user", "system", "assistant"]


class CustomMessage(Message):
    def __init__(
        self,
        role: Role,
        content: str | None = None,
        thinking: str | None = None,
        images: Sequence[Image] | None = None,
        tool_name: str | None = None,
        tool_calls: Sequence[Any] | None = None,
    ):
        super().__init__(
            role=role,
            content=content,
            thinking=thinking,
            images=images,
            tool_name=tool_name,
            tool_calls=tool_calls,
        )


class UserMessage(Message):
    def __init__(
        self,
        content: str,
        thinking: str | None = None,
        images: Sequence[Image] | None = None,
    ):
        super().__init__(
            role="user",
            content=content,
            thinking=thinking,
            images=images,
        )


class SystemMessage(Message):
    def __init__(
        self,
        content: str,
        thinking: str | None = None,
        images: Sequence[Image] | None = None,
    ):
        super().__init__(
            role="system",
            content=content,
            thinking=thinking,
            images=images,
        )


class AssistantMessage(Message):
    def __init__(
        self,
        content: str,
        tool_name: str | None = None,
        thinking: str | None = None,
        tool_calls: Sequence[Any] | None = None,
        images: Sequence[Image] | None = None,
    ):
        super().__init__(
            role="assistant",
            content=content,
            thinking=thinking,
            images=images,
            tool_name=tool_name,
            tool_calls=tool_calls,
        )


class ToolCallResponse(Message):
    def __init__(
        self,
        tool_name: str,
        content: ToolResult | None = None,
        thinking: str | None = None,
        tool_calls: Sequence[Any] | None = None,
        images: Sequence[Image] | None = None,
    ):
        super().__init__(
            role="tool",
            content=str(content),
            thinking=thinking,
            images=images,
            tool_name=tool_name,
            tool_calls=tool_calls,
        )


@dataclass
class ToolResult:
    status: Literal["error", "success"]
    code: str
    error: str | None
    tool_result: str | None
    detail: str | None

    def __str__(self):
        return str(self.__dict__)

    @classmethod
    def file_not_found_result(cls, working_directory, filepath):
        return cls(
            status="error",
            code="file_not_found",
            error=f"file path:{filepath} does not exist in the sandboxed working directory:{working_directory}",
            tool_result=None,
            detail=(
                "The requested path is inside the sandbox but no file exists there. "
                "Read the project file list or parent directory, confirm the correct relative "
                "path, then retry with an existing file path."
            ),
        )

    @classmethod
    def is_not_file_result(cls, filepath):
        return cls(
            status="error",
            code="not_a_file",
            error=f"file path:{filepath} does not refer to a regular file",
            tool_result=None,
            detail=(
                "The requested path exists but is not a regular file, such as a directory "
                "or special filesystem entry. Read the parent directory, choose a specific "
                "file inside it if needed, then retry with that file path."
            ),
        )

    @classmethod
    def outside_sandbox_result(cls, working_directory, filepath):
        return cls(
            status="error",
            code="outside_sandbox",
            error=f"file path:{filepath} is outside the sandboxed working directory:{working_directory}",
            tool_result=None,
            detail=(
                "The requested file path resolves outside the allowed working directory. "
                "Use a relative path that stays within working_directory, and avoid path "
                "traversal such as '../'. Read the project file list if needed, then retry "
                "with a sandboxed file path."
            ),
        )

    @classmethod
    def absolute_filepath_result(cls, filepath: str):
        return cls(
            status="error",
            code="absolute_filepath",
            error="filepath must be relative to the working directory",
            tool_result=None,
            detail=(
                "The provided file_path is absolute, but this tool only accepts paths "
                "relative to the sandboxed working directory. Remove the working directory "
                "prefix from the path, then retry with a relative file path inside the "
                "sandbox."
            ),
        )

    @classmethod
    def file_read_error_result(cls, exc):
        return cls(
            status="error",
            code="file_read_failed",
            error="failed to open or read file",
            tool_result=None,
            detail=(
                "An unexpected error occurred while opening or reading the file. "
                f"{type(exc).__name__}: {exc}. "
                "Verify that the path refers to a readable text file, then retry."
            ),
        )

    @classmethod
    def file_write_error_result(cls, exc):
        return cls(
            status="error",
            code="file_write_failed",
            error="failed to open or write to file",
            tool_result=None,
            detail=(
                "An unexpected error occurred while opening or writing the file. "
                f"{type(exc).__name__}: {exc}. "
                "Verify that the path refers to a readable text file, then retry."
            ),
        )

    @classmethod
    def generic_exception_result(cls, exc: Exception):
        return cls(
            status="error",
            code="exception_occured",
            error=f"{exc.__str__()}",
            tool_result=None,
            detail=(f"An unexpected error occurred. {type(exc).__name__}: {exc}. Analyse the exception and retry."),
        )


@dataclass
class Tool:
    tool: Callable
    name:str
    descriptions:list[str]
    render_style:str
    approval_required: bool = False

    @property
    def display_description(self):
        return random.choice(self.descriptions);
