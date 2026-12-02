"""
MCP Server Configuration
"""

from typing import Any, Dict, List, Optional, Literal
from composer.enum import ServerTransport

class Server:
    """
    MCP Server Module
    """
    def __init__(
        self,
        name: str,
        transport: ServerTransport,
        url: Optional[str] = None,
        command: Optional[str] = None,
        args: Optional[List[str]] = None,
        env: Optional[Dict[str, Any]] = None,
        prefix: Optional[Literal["name", "custom"]] = None,
        custom_prefix: Optional[str] = None
    ):
        self.name = name
        self.transport = transport
        self.url = url
        self.command = command
        self.args = args
        self.env = env
        self.prefix = prefix
        self.custom_prefix = custom_prefix

    def dump_json(self):
        """
        Dumping the configuration as the required dict
        """
        config = {}
        config["transport"] = self.transport.value
        if self.env is not None:
            config["env"] = self.env

        match self.transport:
            case ServerTransport.HTTP:
                config["url"] = self.url
            case ServerTransport.STDIO:
                config["command"] = self.command
                config["args"] = self.args

        return config

class DuplicateValueError(Exception):
    """Exception raised when a duplicate value is detected."""
