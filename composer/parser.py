"""
LLM based provided schema based parser
"""

from typing import Any, Type
from dataclasses import dataclass
from asgiref.sync import async_to_sync
from pydantic import BaseModel
from langchain_core.messages import AIMessage
from composer.thread import Thread
from composer.llm import LLM

@dataclass(frozen=True, slots=True)
class ParseError:
    """
    Parsing Error
    """
    raw: AIMessage
    error: Any

class Parser:
    """
    LLM powered Parser, required LLM and 
    the pydantic basemodel based model as response schema 
    """
    def __init__(self, model: LLM, response_schema: Type[BaseModel]):
        self.model = model.connect().with_structured_output(
            response_schema,
            include_raw=True,
        )

    async def ainvoke(self, thread: Thread):
        """
        async invoke function
        """
        response = await self.model.ainvoke(list(thread))
        if response.get("parsing_error") is None:
            return response.get("parsed")
        return ParseError(response.get("raw"), response.get("parsing_error", None))

    def invoke(self, thread: Thread):
        """
        sync invoke function
        """
        return async_to_sync(self.ainvoke)(
            thread=thread
        )
