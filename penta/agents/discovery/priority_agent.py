import sys
import asyncio
import logging
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from composer import Agent, Thread, Parser
from composer.parser import ParseError
from composer.config import MCPClient
from penta.agents.common import (
    llm, 
    get_mcp_skills, 
    get_or_create_from_task, 
    update_task, 
    update_chat_session
)
from penta.schemas import (
    Task, 
    Part,
    EventQueue,
    AgentSkill,
    AgentCard,
    CheckBreakReason,
)
from penta.enums import Status
from penta.mcps import taskmanager_server
from penta.prompts import PRIORITY_ASSIGNING_AGENT_PROMPT, INPUT_REQUIRED
from typing import Optional, cast

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logger.propagate = False
if not logger.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    logger.addHandler(_handler)


client = MCPClient(
    servers=[taskmanager_server],
)

tools = asyncio.run(client.get_tools()) or []

agent = Agent(
    model=llm,
    tools=tools,
)

parser = Parser(
    model=llm,
    response_schema=CheckBreakReason,
)

priority_assigning_agent_skill = AgentSkill(
    name="priority assigning agent",
    skill=(
        "agent that assigns priority to discovered directories based on their sensitivity and importance."
        "add new column `priority` in `directories` table to store the priority of the directory."
        "The priority can be `high`, `medium`, or `low`."
    ),
)

priority_assigning_agent_card = AgentCard(
    name="priority_assigning_agent",
    description=(
        "Agent that assigns priority to discovered directories based on their sensitivity and importance."
        "add new column `priority` in `directories` table to store the priority of the directory."
        "The priority can be `high`, `medium`, or `low`."
    ),
    skills=[priority_assigning_agent_skill]
)

async def priority_assigning_agent(task: Task):
    skill = ""
    skill_servers = [taskmanager_server]
    for server in skill_servers:
        try:
            await get_mcp_skills(skill, server, client)
            logger.info(f"Loaded skills for {server.name} MCP server successfully")
        except Exception as e:
            logger.error(f"Failed to load skills for {server.name} MCP server: {e}")
            pass

    # skill += f"\n##########\nSKILL TO PERFORM RECON\n##########\n\n{recon_skill}\n---\n"
    logger.info("Loaded recon skill successfully")

    query = task.query

    event_queue, thread = await get_or_create_from_task(task)
    if not isinstance(event_queue, EventQueue):
        return event_queue

    await update_task(
        task,
        event_queue,
        Part(
            status=Status.RECEIVED,
            text=query
        )
    )
    
    if thread is None:
        thread = Thread(
            compression_prompt= (
                "compress the chat histroy into concise and relevant summary with stateful decision "
                "and current state and from where to proceed next"
            ),
            compression_token_limit=28_000,
        )
        thread.append(
            SystemMessage(
                PRIORITY_ASSIGNING_AGENT_PROMPT + skill + INPUT_REQUIRED
            )
        )
    thread.append(HumanMessage(content=task.query))
    response = await agent.ainvoke(thread)

    if not isinstance(response, dict):
        raise TypeError(f"Expected structured output, got {type(response).__name__}")

    thread.append(
        HumanMessage("what's the status of final response?")
    )
    parsed_response = await parser.ainvoke(thread=thread)
    if isinstance(ParseError, parsed_response):
        await update_task(task, event_queue, Part(
            status=Status.FAILED,
            text=f"Parse error: {parsed_response.error}",
        ))
    elif isinstance(CheckBreakReason, parsed_response):
        if parsed_response.status == "input_required":
            await update_task(task, event_queue, Part(
                status=Status.INPUT_REQUIRED,
                text=parsed_response.model_dump_json(indent=4),
            ))
        else:
            await update_task(
                task,
                event_queue,
                Part(
                    status=Status.COMPLETED,
                    text=str(response.content) if isinstance(response, AIMessage) else "Error AIMessage not recieved"
                )
            )
    else:
        await update_task(
            task,
            event_queue,
            Part(
                status=Status.FAILED,
                text=str(response.content) if isinstance(response, AIMessage) else "Error AIMessage not recieved"
            )
        )

    await update_chat_session(
        task,
        thread
    )

    event_queue_dump = event_queue.model_dump_json(indent=4)
    logger.info(event_queue_dump)

    return(event_queue_dump)