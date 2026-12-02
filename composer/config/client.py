"""
MCP client Module
"""

from typing import List, Optional, Dict, Any, Union
from langchain_mcp_adapters.client import MultiServerMCPClient
from composer.config.server import Server, DuplicateValueError


class MCPClient:
    """
    mcp client module configurations
    """
    client: Optional[MultiServerMCPClient]

    def __init__(
        self,
        servers: Union[List[Server], Server]
    ):
        self.servers = servers if isinstance(servers, list) else [servers]
        self.names = [server.name for server in self.servers]
        self.client = None

    def connect(self):
        """
        connect with servers
        """
        servers = {}
        for server in self.servers:
            if server.name in servers:
                return DuplicateValueError(f"server name {server.name} found twice")
            servers[server.name] = server.dump_json()

        self.client = MultiServerMCPClient(servers)

    def append(self, server: Server):
        """
        append new server with cheching duplicate named server addition
        """
        if server.name in self.names:
            return DuplicateValueError(f"server with name {server.name} already there")
        self.servers.append(server)
        return True

    def _ensure_connected(self):
        if self.client is None:
            self.connect()

    async def get_tools(self):
        """
        list all tools with prefix based allowed modifications
        """
        self._ensure_connected()

        if self.client is None:
            return
        
        combined_tools = []
        for server in self.servers:
            tools = await self.client.get_tools(server_name=server.name) or []
            if server.prefix is not None:
                prefix = server.name if server.prefix == "name" else server.custom_prefix or server.name
                for tool in tools:
                    tool.name = prefix + "_" + tool.name
            combined_tools.extend(tools)

        return combined_tools

    async def list_prompts(self, server_name: str):
        """
        list prompts
        """
        self._ensure_connected()

        if self.client is None:
            return

        async with self.client.session(server_name) as session:
            result = await session.list_prompts()

        return result.prompts or []

    async def list_resources(self, server_name: str):
        """
        list resources
        """
        self._ensure_connected()

        if self.client is None:
            return

        async with self.client.session(server_name) as session:
            result = await session.list_resources()

        return result.resources or []

    async def get_prompt(
        self,
        server_name: str,
        prompt_name: str,
        arguments: Optional[Dict[str, Any]] = None
    ):
        """
        fetch prompt
        """
        self._ensure_connected()

        if self.client is None:
            return

        return await self.client.get_prompt(
            server_name=server_name,
            prompt_name=prompt_name,
            arguments=arguments
        )

    async def get_resource(
        self,
        server_name: Optional[str] = None,
        uris: Optional[Union[str, List[str]]] = None
    ):
        """
        fetch resource
        """
        self._ensure_connected()

        if self.client is None:
            return

        return await self.client.get_resources(
            server_name=server_name,
            uris=uris
        )
