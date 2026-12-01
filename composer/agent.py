"""
Agent Module
"""

import asyncio
import logging
import sys
import json
from typing import List, Iterator, AsyncIterator, Any, Optional, cast
from asgiref.sync import async_to_sync
from langchain_core.messages import ToolMessage
from rapidfuzz import process, fuzz, utils
from composer.thread import Thread
from composer.internal import InternalTools
from composer.llm import LLM

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
logger.propagate = False
if not logger.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    logger.addHandler(_handler)


# def run_sync(coro):
#     """
#     running the function as sync
#     """
#     try:
#         asyncio.get_running_loop()
#     except RuntimeError:
#         return asyncio.run(coro)

#     result: List[Any] = []
#     error = []

#     def runner():
#         try:
#             result.append(asyncio.run(coro))
#         except (RuntimeError, ValueError) as e:
#             error.append(e)

#     thread = threading.Thread(target=runner)
#     thread.start()
#     thread.join()

#     if error:
#         raise error[0]

#     return result[0]

class Agent:
    """
    Agent class
    """
    def __init__(self, model: LLM, tools: Optional[List] = None):
        self.model = model.connect()
        self.tools = tools
        self.tool_map = {}
        if self.tools:
            self.tools.extend(InternalTools.tools())
            self.model = self.model.bind_tools(self.tools)
            self.tool_map = {tool.name: tool for tool in self.tools}
        self.tool_names = self.tool_map.keys()


    async def invoke_tool(self, name: str, args: dict):
        """
        async invoking llm provided tools
        """
        logger.info("Invoking tool: %s", name)
        try:
            if name not in self.tool_names:
                best_match, _, _ = process.extractOne(
                    name,
                    self.tool_names,
                    scorer=fuzz.WRatio,
                    processor=utils.default_process,
                )
                logger.info("Provided wrong tool name %s, it could be %s", name, best_match)
                return f"Wrong tool name provided, Did you mean: `{best_match}`? If yes use this without and extra prefix or suffix"
            result = await self.tool_map[name].ainvoke(args)
            logger.info("Invoked tool: %s completed successfully", name)
        except (ValueError, KeyError, TimeoutError, KeyboardInterrupt) as e:
            result = f"Error: {e}"
            logger.info("Invoked tool: %s completed with error: %s", name, e)
        if isinstance(result, dict):
            result = json.dumps(result, indent=2, ensure_ascii=False)
        if not isinstance(result, str):
            result = str(result)
        return result


    async def ainvoke(self, thread: Thread, self_append: bool = True):
        """
        async invoking llm 
        """
        if thread.tail is not None:
            thread = thread.tail
        thread.agent = cast(Any, self)
        while True:
            response = await self.model.ainvoke(list(thread))

            if response.additional_kwargs.get("reasoning_content"):
                logger.info("Agent Thinking: %s", response.additional_kwargs.get("reasoning_content"))
            
            if not self_append:
                thread.agent = None
                return response
                
            thread.append(response)
            if response.tool_calls:
                logger.info("Total tool calls: %s", len(response.tool_calls))
                logger.info("Tool calls: %s", [tool['name'] for tool in response.tool_calls])

                async def run_call(tool):
                    result = await self.invoke_tool(tool["name"], tool["args"])
                    return ToolMessage(
                        name=tool["name"],
                        content=result,
                        tool_call_id=tool["id"],
                    )

                for tool_message in await asyncio.gather(
                    *(run_call(tool) for tool in response.tool_calls)
                ):
                    thread.append(tool_message)

            else:
                thread.agent = None
                return response


    def invoke(self, thread: Thread, self_append: bool = True):
        """
        invoking llm as sync
        """
        return async_to_sync(self.ainvoke)(
            thread=thread,
            self_append=self_append,
        )


    async def astream(
        self,
        thread: Thread,
        self_append: bool = True,
    ) -> AsyncIterator[Any]:
        """
        streamable llm calling as async
        """

        if thread.tail is not None:
            thread = thread.tail

        thread.agent = cast(Any, self)

        try:
            while True:
                response: Any = None
                async for chunk in self.model.astream(list(thread)):
                    yield chunk

                    if response is None:
                        response = chunk
                    else:
                        response = response + chunk
                        
                if not self_append:
                    return

                if response is None:
                    return

                thread.append(response)

                if response.tool_calls:
                    logger.info("Total tool calls: %s", len(response.tool_calls))
                    logger.info("Tool calls: %s", [tool['name'] for tool in response.tool_calls])
    
                    async def run_call(tool):
                        result = await self.invoke_tool(tool["name"], tool["args"])
                        return ToolMessage(
                            name=tool["name"],
                            content=result,
                            tool_call_id=tool["id"],
                        )

                    for tool_message in await asyncio.gather(
                        *(run_call(tool) for tool in response.tool_calls)
                    ):
                        thread.append(tool_message)

                else:
                    return

        finally:
            thread.agent = None

    def stream(
        self,
        thread: Thread,
        self_append: bool = True,
    ) -> Iterator[Any]:
        """
        streamable llm calling as sync
        """

        return async_to_sync(self.astream)(
            thread=thread,
            self_append=self_append
        )


    def __ror__(self, thread: Thread):
        return self.invoke(thread)
