import dotenv
import ollama
import os
import sys
import argparse

from core.schemas import SYSTEM_PROMPT_TEMPLATE, Tool
from tools import (
    get_file_content,
    create_directory,
    create_file,
    overwrite_file,
    replace_in_file,
    run_python_program,
    list_files,
    get_directory_tree,
)
from agent import Codeth
import config


dotenv.load_dotenv()


def main():

    parser = argparse.ArgumentParser(prog="codeth", description="A sandboxed coding agent.")
    parser.add_argument(
        "working_directory", default=config.WORKING_DIRECTORY, help="Directory the agent is sandboxed to"
    )
    parser.add_argument("--model", default=config.MODEL, help="Ollama model to use")
    parser.add_argument(
        "--iterations", default=config.MAX_ITERATIONS, help="Maximum tool call iterations for each prompt"
    )
    parser.add_argument("--verbose", action="store_true", help="Show every tool call and its arguments")
    args = parser.parse_args()

    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(working_directory=args.working_directory)

    client = ollama.Client(host=os.getenv("OLLAMA_HOST"))

    codeth = Codeth(
        client=client,
        working_directory=args.working_directory,
        system_prompt=system_prompt,
        model=args.model,
        iterations=int(args.iterations),
        verbose=args.verbose,
    )

    codeth.add_tool(
        Tool(
            get_file_content,
            name="get_file_content",
            descriptions=["Reading file contents", "Fetching file contents", "Loading file", "Retrieving file"],
            render_style="compact",
        )
    )
    codeth.add_tool(
        Tool(
            list_files,
            name="list_files",
            descriptions=["Scanning the directory", "Listing files", "Browsing directory", "Exploring directory"],
            render_style="compact",
        )
    )
    codeth.add_tool(
        Tool(
            get_directory_tree,
            name="get_directory_tree",
            descriptions=[
                "Looking at the directory tree",
                "Mapping directory structure",
                "Building directory tree",
                "Inspecting directory layout",
            ],
            render_style="compact",
        )
    )
    codeth.add_tool(
        Tool(
            overwrite_file,
            name="overwrite_file",
            descriptions=["Overwriting file", "Replacing file contents", "Writing over file"],
            render_style="python",
            approval_required=True,
        )
    )
    codeth.add_tool(
        Tool(
            create_file,
            name="create_file",
            descriptions=["Creating file", "Making new file", "Initializing file"],
            render_style="python",
        )
    )
    codeth.add_tool(
        Tool(
            create_directory,
            name="create_directory",
            descriptions=["Creating directory", "Making new directory", "Initializing directory"],
            render_style="compact",
        )
    )
    codeth.add_tool(
        Tool(
            replace_in_file,
            name="replace_in_file",
            descriptions=["Editing file", "Patching file", "Updating file contents", "Modifying file"],
            render_style="python",
        )
    )
    codeth.add_tool(
        Tool(
            run_python_program,
            name="run_python_program",
            descriptions=["Running python file", "Executing python script", "Launching python program"],
            render_style="compact",
            approval_required=True,
        )
    )

    codeth.loop()


if __name__ == "__main__":
    main()
