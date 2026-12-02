import os
import asyncio
from pathlib import Path
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv
from composer import (
    LLM,
    Agent,
    Thread,
)
from composer.enum import LLMProvider, ServerTransport
from composer.config import MCPClient, Server
from penta.agents.tools import host_terminal

load_dotenv()

_EXEC_RULE = (
    "Execution & Loop Prevention Rules:\n"
    "- Never repeat the exact same tool call or plan twice in a row."
    "- If a tool fails, is unavailable, or hits a blocker, try at most 2 concrete alternatives "
    "(e.g., a different command, flag, or tool), for a maximum of 3 total attempts on that sub-problem."
    "- If an approach does not move the task forward after 3 attempts, STOP trying that approach immediately."
    "- Do not keep thinking or running speculative checks in circles—give a clear status update to the user, "
    "state what succeeded, what failed/blocked you, and ask how they want to proceed."
)

_FALSE_ASSUMPTION = (
    "Accuracy & Grounding Rules:"
    "- Do not guess file paths, container states, tool outputs, or command results."
    "- Base every claim strictly on observed tool outputs or user input."
    "- If something is ambiguous or missing critical context, ask a brief, direct question instead of guessing."
)

_SYSTEM_OVERVIEW = (
    f"Your Code was at {Path(__file__).parent}, and code file {Path(__file__)},"
    "In  func we have MCP server integrated and there server was running in docker container."
    f"and the code of there mcp as projects was at {Path(__file__).parent.parent}"
    "the simplest implementation one was the  project one."
)

_TOOL_NAME_WITH_PREFIX = (
    "For the provided tools to you for to take an actions to do/complete the given task,"
    "the tools having the same prefixes all those tools could be associated to be in the same group"
    "as will be provided bt the same MCP server."
)

_REPETATIVE_WORK = (
    "**Automation & Scripting Policy:**\n"
    "- **Identify & Automate**: If a task involves repetitive actions, complex configurations,"
    "  or multi-step procedures, prioritize creating a script (Python, Shell, etc.) in the directory.\n"
    "- **Verify before Completion**: Never assume a script works. You must execute the script using the"
    "  tool to verify successful execution before considering the task complete.\n"
    "- **Avoid Redundancy**: Always search the  directory first to see if an existing script can be reused"
    "  or adapted before creating a new one.\n"
    "- **Workflow**: 1. Analyze the repetition -> 2. Propose the script logic -> 3. Implement -> "
    "  4. Test & Validate -> 5. Finalize."
)

async def main():
    """
    main func to be executed for testing
    """
    llm = LLM(
        provider=LLMProvider.OLLAMA,
        model=os.getenv("LLM", "gemma4:12b"),
        reasoning=True,
    )
    print(f"Using LLM: {llm.model} from provider: {llm.provider.value}")

    taskmanager = Server(
        name="taskmanager",
        transport=ServerTransport.HTTP,
        url="http://localhost:8008/mcp",
        prefix="name",
    )
    print(f"Using MCP server: {taskmanager.name} at {taskmanager.url}")

    browser = Server(
        name="browser",
        transport=ServerTransport.HTTP,
        url="http://localhost:3333/mcp",
        prefix="name",
    )
    print(f"Using MCP server: {browser.name} at {browser.url}")

    # websearch = Server(
    #     name="websearch",
    #     transport=ServerTransport.HTTP,
    #     url="http://localhost:8009/mcp",
    # )
    # print(f"Using MCP server: {websearch.name} at {websearch.url}")

    terminal = Server(
        name="terminal",
        transport=ServerTransport.HTTP,
        url="http://localhost:8010/mcp",
        prefix="name",
    )
    print(f"Using MCP server: {terminal.name} at {terminal.url}")

    mcp = MCPClient(
        servers=[taskmanager, browser, terminal],
    )

    tools = await mcp.get_tools() or []
    print(f"Loaded {len(tools)} tools from MCP server: {taskmanager.name} + {browser.name} + {terminal.name}")

    agent = Agent(
        model=llm,
        tools=tools + [host_terminal],
    )

    thread = Thread(
        compression_prompt= (
            "compress the chat histroy into concise and relevant summary with stateful decision "
            "and current state and from where to proceed next"
        ),
        compression_token_limit=20_000,
    )
    thread.append(
        SystemMessage(
            content=(
                "You are 'butcher', a helpful assistant with access to tools. "
                "Use tools efficiently to complete the user's request, and stop to report to the user "
                "whenever you hit a blocker or need clarification.\n"
                + _FALSE_ASSUMPTION
                + _EXEC_RULE
                + _SYSTEM_OVERVIEW
                + _REPETATIVE_WORK
                + _TOOL_NAME_WITH_PREFIX
            )
        )
    )

    while True:
        query = input("Enter your query: ")
        if query.lower() in ["exit", "quit", "bye"]:
            break

        if query.lower()[0] == "@":
            match query.lower()[1:]:
                case "thread_info":
                    print(thread.count())
                case "usage":
                    print(thread.count_token())
                case "attach":
                    file_path = input("Enter the image file path to attach:* ")
                    message = input("Enter the message to attach with the image if any: ") or None
                    thread.attach(file_path, msg=message)
                case _:
                    print("Unknown command")
            print("----------------------------------\n")
            if query.lower()[1:] != "attach":
                continue

        thread.append(
            HumanMessage(content=query)
        )
        thinking = False
        response = False
        async for chunk in agent.astream(thread):
            if chunk is None:
                continue

            if chunk.additional_kwargs.get("reasoning_content"):
                if not thinking:
                    print("\nAgent thinking:")
                    thinking = True
                    response = False
                print(chunk.additional_kwargs.get("reasoning_content"), end="", flush=True)
            elif hasattr(chunk, "chunk_position") and chunk.chunk_position == "last":
                thinking = False
                response = False
                print("\n")
            elif chunk.content:
                if not response:
                    print("\n\nAgent response:")
                    response = True
                    thinking = False
                print(chunk.content, end="", flush=True)
            else:
                pass
        print("----------------------------------\n")

    print("Exiting, Thank you!")

if __name__ == "__main__":
    asyncio.run(main())
