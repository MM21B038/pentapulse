"""
Testing MCP Server tool calling manually
"""

import asyncio
import json
from composer.enum import ServerTransport
from composer.config import MCPClient, Server

async def main():
    """
    main func to executue the overall test
    """
    taskmanager = Server(
        name="taskmanager",
        transport=ServerTransport.HTTP,
        url="http://localhost:8008/mcp",
        prefix="custom"
    )

    client = MCPClient(taskmanager)
    tools = await client.get_tools()
    for tool in tools:
        print(tool)
        print("\n\n")



if __name__ == "__main__":
    asyncio.run(main())
