import os
import asyncio
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv
from composer import (
    LLM,
    Agent,
    Thread,
)
from composer.enum import LLMProvider, ServerTransport
from composer.config import MCPClient, Server

load_dotenv()

async def main():
    llm = LLM(
        provider=LLMProvider.OLLAMA,
        model=os.getenv("LLM", "mimo-v2.6"),
        reasoning=True,
    )
    print(f"Using LLM: {llm.model} from provider: {llm.provider.value}")

    server = Server(
        name="taskmanager",
        transport=ServerTransport.HTTP,
        url="http://localhost:8008/mcp",
    )
    print(f"Using MCP server: {server.name} at {server.url}")

    mcp = MCPClient(
        servers=[server],
    )

    tools = await mcp.get_tools() or []
    print(f"Loaded {len(tools)} tools from MCP server: {server.name}")

    agent = Agent(
        model=llm,
        tools=tools,
    )

    thread = Thread()
    thread.append(
        SystemMessage(
            content=(
                "you are a helpful assistant that can run tools, "
                "perform tasks using multiple tool calls and answer to user query"
            )
        )
    )

    while True:
        query = input("Enter your query: ")
        if query.lower() == "exit":
            break

        thread.append(
            HumanMessage(content=query)
        )

        response = await agent.ainvoke(thread)
        print(f"Agent thinking: {response.additional_kwargs.get('reasoning_content', 'No reasoning info available')}")
        print(f"Agent response: {response.content}")
        print(f"full response: {response}")
        print("---")

    print("Exiting, Thank you!")

if __name__ == "__main__":
    asyncio.run(main())