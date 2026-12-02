
from typing import Optional, Literal
from langchain_core.tools import tool
from composer.thread import Thread

class InternalTools:
    @classmethod
    def tools(cls):
        @tool("collapsed_tool_result", description="Fetch old collapsed tool result or the limit size exceed tool result using tool call id and how much part of tool result need to explore.\n Use limit to be partial for to look at that much part of the tool result at a time.")
        async def collapsed_tool_result(
            tool_call_id: str,
            limit: Literal["full", "partial"] = "full",
            start_idx: Optional[int] = None,
            end_idx: Optional[int] = None
        ) -> str:
            file_path = Thread.get_tool_result_path() / tool_call_id
            try:
                text = file_path.read_text(encoding="utf-8")
                if limit != "full":
                    if text.split("\n") < end_idx:
                        text = "\n".join(text.split("\n")[start_idx:end_idx])
                    else:
                        text = "\n".join(text.split("\n")[start_idx:])
                return text
            except Exception as e:
                return str(e)

        @tool("collapsed_tool_result_size", description="fetch total no of lines in the tool result before using collapsed_tool_result as with limit partial")
        async def collapsed_tool_result_size(
            tool_call_id: str,
        ) -> str:
            file_path = Thread.get_tool_result_path() / tool_call_id
            try:
                return len(file_path.read_text(encoding="utf-8").split("\n"))
            except Exception as e:
                return str(e)

        return [collapsed_tool_result, collapsed_tool_result_size]