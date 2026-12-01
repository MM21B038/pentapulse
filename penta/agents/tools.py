import asyncio
import json
from langchain_core.tools import tool
from penta.schemas import Task, InvokeAgentRequest

@tool(
    "invoke_agent",
    args_schema=InvokeAgentRequest
)
async def invoke_agent(
    name: str,
    query: str,
    channel: str | None = None,
    a2a_task_id: str | None = None
):
    """
    Invoke agent to assign task to perform particular task
    Work on agent communication channel protocol
    In case of the response to the Input Required Status by the agent run tool 
    with query as the respose to that Input Required with `a2a_task_id`as required.
    """
    from penta.agents.discovery import agents

    try:
        if name in agents:
            return await agents[name](
                Task(
                    query=query,
                    channel=channel,
                    a2a_task_id=a2a_task_id
                )
            )
        else:
            return f"wrong agent name provided {name}"
    except Exception as e:
        return str(e)

@tool(
    "host_terminal"
)
async def host_terminal(command: str):
    """
    terminal through which you can access run commands on the host system 
    not inside docker container
    """
    process = await asyncio.create_subprocess_shell(
        command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()
    if process.returncode != 0:
        return f"Error: {stderr.decode()}"
    return json.dumps(
        {
            "output": stdout.decode(),
            "error": stderr.decode(),
            "returncode": process.returncode,
        },
        ensure_ascii=False,
        indent=4
    )