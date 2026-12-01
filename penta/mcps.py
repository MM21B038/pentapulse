"""
MCP Servers Configurations
"""

from composer.config import Server
from composer.enum import ServerTransport

taskmanager_server = Server(
    name="taskmanager",
    transport=ServerTransport.HTTP,
    url="http://localhost:8008/mcp",
)

webagent_server = Server(
    name="webagent",
    transport=ServerTransport.HTTP,
    url="http://localhost:3333/mcp",
)

kali_terminal_server = Server(
    name="kaliterminal",
    transport=ServerTransport.HTTP,
    url="http://localhost:8010/mcp",
)
