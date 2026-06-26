import random
from rich.markdown import Markdown
from rich.text import Text
from rich.console import Console, Group
from rich.panel import Panel
from rich.syntax import Syntax
from ollama import Message
from rich.prompt import Prompt
from rich.rule import Rule
from rich.table import Table
from rich.pretty import Pretty


from core.schemas import ToolCallResponse, UserMessage, SystemMessage, AssistantMessage, ToolResult,THINKING_MESSAGES


from ollama import Message

class Codeth:
    def __init__(self, client,working_directory, system_prompt, model,iterations, verbose):
        self.client = client
        self.working_directory=working_directory
        self.system_prompt = system_prompt
        self.model = model
        self.verbose = verbose
        self.messages = [SystemMessage(content=system_prompt)]
        self.tools={}
        self.tokens = 0
        self.iterations=iterations
        self.console = Console()
        self.thinking_messages=THINKING_MESSAGES
        self.commands={
            "bye": lambda:"break",
            "clear":self._cmd_clear,
            "verbose":self._cmd_verbose,
            "tokens":self._cmd_tokens,
            "messages":self._cmd_messages,
            "model":self._cmd_model,
            "iterations":self._cmd_max_iterations,
        }
        self.setter_commands={
            "model":self._cmd_set_model,
            "iterations":self._cmd_set_max_iterations
        }

    def add_tool(self,tool):
        self.tools[tool.name]=tool

    def call_tool(self,called_tool, arguments):
        tool: callable = self.tools.get(called_tool, None).tool

        if not tool:
            return f"Error: tool '{called_tool}' not found"

        provided_dir=arguments.pop("working_directory", None)

        if(provided_dir=='.'):
            provided_dir=self.working_directory

        if provided_dir!=self.working_directory:
           return ToolResult(
                status="error",
                code="working_directory_mismatch",
                error=f"provided working directory '{provided_dir}' does not match the actual working directory '{self.working_directory}'",
                tool_result=None,
                detail=(
                    "The working directory passed to this tool does not match the configured sandbox root. "
                    "Ensure you are passing the correct working directory and retry."
                ),
            )

        result = tool(self.working_directory, **arguments)

        return result
    
    def _cmd_clear(self):
        self.console.clear()


    def _cmd_verbose(self):
        self.verbose = not self.verbose
        self.console.print(Panel(
            Text(f"{'on' if self.verbose else 'off'}", style="bold"),
            title="[bold cyan]Verbose",
            title_align="left",
            border_style="cyan",
        ))


    def _cmd_tokens(self):
        self.console.print(Panel(
            Text(f"{self.tokens}", style="bold"),
            title="[bold cyan]Tokens",
            title_align="left",
            border_style="cyan",
        ))


    def _cmd_messages(self):
        self.console.print(Panel(
            Pretty(self.messages),
            title="[bold cyan]Messages",
            title_align="left",
            border_style="cyan",
        ))


    def _cmd_model(self):
        self.console.print(Panel(
            Text(self.model, style="bold"),
            title="[bold cyan]Model",
            title_align="left",
            border_style="cyan",
        ))


    def _cmd_max_iterations(self):
        self.console.print(Panel(
            Text(f"{self.iterations}", style="bold"),
            title="[bold cyan]Max Iterations",
            title_align="left",
            border_style="cyan",
        ))


    def _cmd_set_model(self, value):
        self.model = value
        self.console.print(Panel(
            Text(self.model, style="bold"),
            title="[bold cyan]Model",
            title_align="left",
            border_style="cyan",
        ))


    def _cmd_set_max_iterations(self, value):
        self.iterations = int(value)
        self.console.print(Panel(
            Text(f"{self.iterations}", style="bold"),
            title="[bold cyan]Max Iterations",
            title_align="left",
            border_style="cyan",
        ))

    
    def handle_commands(self,cmd:str):
        cmd=cmd.removeprefix(".")

        if "=" in cmd:
            key,value=cmd.split("=",1)
            handler=self.setter_commands.get(key)
            return handler(value) or "continue"
        else:
            handler=self.commands.get(cmd)
            return handler() or "continue"
        

    def loop(self):

        first_iteration = True

        while True:
            try:
                if not first_iteration:
                    self.console.print()
                    self.console.print(Rule(style="dim"))
                    self.console.print()

                first_iteration = False

                prompt = Prompt.ask("[bold red]❯[/bold red]")
                self.console.print()
            except KeyboardInterrupt:
                break

            if prompt.startswith("."):
                action=self.handle_commands(prompt)

                if action=="break":
                    break

                continue

            self.messages.append(UserMessage(content=prompt))

            model_responded = True
            final_response=None

            with self.console.status(Text(random.choice(self.thinking_messages)), spinner="dots") as status:
                for _ in range(self.iterations):
                    try:
                        response = self.client.chat(
                            model=self.model, messages=self.messages, tools=[value.tool for value in self.tools.values()]
                        )
                    except Exception as e:
                        self.console.print(
                            Panel(
                                Text(f"{e}", style="red"),
                                title="[bold red]Error",
                                title_align="left",
                                border_style="red",
                            )
                        )
                        model_responded = False
                        break

                    if not response:
                        print("Errror : malformed response from the model api")
                        break

                    self.tokens += response.prompt_eval_count + response.eval_count

                    self.messages.append(response.message)

                    if response.message.tool_calls:
                        for tool_call in response.message.tool_calls:
                            function = tool_call.function.name

                            args = tool_call.function.arguments

                            tool = self.tools.get(function)

                            if tool.approval_required:
                                if tool.render_style == "python":
                                    self.console.print(
                                        Panel(
                                            Group(
                                                Text(tool.display_description),
                                                Syntax(args["content"], lexer="python", line_numbers=True),
                                            ),
                                            title="Approval Needed",
                                            style="bold cyan",
                                        ),
                                    )
                                else:
                                    self.console.print(
                                        Panel(
                                            Group(
                                                Text(tool.description, style="bold"),
                                                Syntax(args["content"], lexer="python", line_numbers=True),
                                            ),
                                            title="[bold yellow]⚠ Approval Required",
                                            title_align="left",
                                            border_style="yellow",
                                        ),
                                    )
                                    approval = self.console.input(Text("  Approve? (y/n) → ", style="bold yellow"))
                                    if approval == "n":
                                        self.messages.append(
                                            ToolCallResponse(
                                                tool_name=function,
                                                content=ToolResult(
                                                    status="error",
                                                    code="user_denied_approval",
                                                    error=None,
                                                    tool_result=None,
                                                    detail=(
                                                        "The requested tool call was not executed because the user "
                                                        "did not grant approval."
                                                    ),
                                                ),
                                            )
                                        )
                                        continue

                            if self.verbose:
                                if tool.render_style == "python":
                                    self.console.print(
                                        Panel(
                                            Syntax(args["content"], lexer="python", line_numbers=True, theme="monokai"),
                                            title=f"[bold cyan]⚙  {tool.display_description}",
                                            title_align="left",
                                            border_style="cyan",
                                            padding=(1, 2),
                                        ),
                                    )
                                else:
                                    args_table = Table.grid(padding=(0, 2))
                                    args_table.add_column(style="dim cyan", no_wrap=True)
                                    args_table.add_column(style="white")
                                    for key, value in args.items():
                                        args_table.add_row(key, str(value))

                                    self.console.print(
                                        Panel(
                                            args_table,
                                            title=f"[bold cyan]⚙  {tool.display_description}",
                                            title_align="left",
                                            border_style="cyan",
                                            padding=(0, 2),
                                        ),
                                    )
                                self.console.print()
                            else:

                                last = getattr(self.console, "_last_tool_name", None)
                                if function != last:
                                    self.console.print(Text(f"  ✓ {tool.display_description}", style="dim white"))
                                    self.console._last_tool_name = function

                            result = self.call_tool(called_tool=function, arguments=args)

                            self.messages.append(ToolCallResponse(tool_name=function, content=result))

                    if response.message.content:
                        final_response=response.message.content
                        self.console.print(
                            Panel(
                                Markdown(response.message.content),
                                title="[bold green]Codeth",
                                title_align="left",
                                border_style="green",
                                padding=(1, 2),
                            )
                        )
                        break

            if model_responded:
                if not final_response:
                    self.console.print(
                        Panel(
                            Text("Maximum iterations reached without a final response. Requesting summary…", style="dim"),
                            title="[bold yellow]⚠ Iteration Limit Reached",
                            title_align="left",
                            border_style="yellow",
                        )
                    )
                    try:
                        summary_response = self.client.chat(
                            model=self.model,
                            messages=self.messages + [UserMessage(content=(
                                "You have reached the maximum number of iterations. "
                                "Based on everything you have done so far, give a concise final response summarising what was accomplished and what remains."
                            ))],
                        )
                        self.console.print(
                            Panel(
                                Markdown(summary_response.message.content),
                                title="[bold green]Codeth",
                                title_align="left",
                                border_style="green",
                                padding=(1, 2),
                            )
                        )
                        self.messages.append(AssistantMessage(content=summary_response.message.content))
                    except Exception as e:
                        self.console.print(Panel(
                            Text(f"{e}", style="red"),
                            title="[bold red]Error",
                            title_align="left",
                            border_style="red",
                        ))

                else:
                    self.messages.append(AssistantMessage(content=response.message.content))
