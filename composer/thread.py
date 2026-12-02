import json
import base64
from typing import List, Optional, Union
from pathlib import Path
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, ToolMessage
import tiktoken
from dotenv import load_dotenv
from composer.rules import ToolHideRule, AutoToolHideRule
load_dotenv()

def encode_image(image_path):
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")

class Thread:
    messages: List[Union[AIMessage, HumanMessage, ToolMessage, SystemMessage]]
    root: Optional["Thread"]
    parent: Optional["Thread"]
    child: Optional["Thread"]
    tail: Optional["Thread"]

    def __init__(
        self, 
        messages: Optional[List[Union[AIMessage, HumanMessage, ToolMessage, SystemMessage]]] = None, 
        system_prompt: Optional[Union[str, SystemMessage]] = None,
        compression_prompt: Optional[str] = None,
        compression_token_limit: Optional[int] = None,
        tool_hide_rules: Optional[List[Union[ToolHideRule, AutoToolHideRule]]] = None   
    ):
        self.messages = []
        self.system_prompt = system_prompt
        self.compression_prompt = compression_prompt
        self.compression_token_limit = compression_token_limit
        self.agent = None
        self.encoder = tiktoken.encoding_for_model("gpt-4o-mini")
        self.root = None
        self.parent = None
        self.child = None
        self.tail = None
        self.tool_hide_rules = tool_hide_rules
        self.path = Path.cwd() / "tool_results"
        self.path.mkdir(parents=True, exist_ok=True)

        
        if messages is not None:
            index = self._find_system_message(messages)
            if index == -1 or index == 0:
                self.messages = messages
            else:
                raise ValueError(
                    f"system message not at the starting, it was found at {index} index"
                )
                    
        if self.system_prompt is not None:
            index = self._find_system_message(self.messages)
            if isinstance(self.system_prompt, str):
                self.system_prompt = SystemMessage(self.system_prompt)
            if index == 0:
                self[0] = self.system_prompt
            elif index == -1:
                self.messages = [self.system_prompt] + self.messages
            else:
                self.messages = [self.system_prompt] + self.messages[:index] + (self.messages[index + 1:] if len(self.messages) >= index + 1 else [])

    @classmethod
    def from_model_dump(cls, data):
        messages = []
        for m in data:
            if m["type"] == "human":
                messages.append(HumanMessage(**m))
            elif m["type"] == "ai":
                messages.append(AIMessage(**m))
            elif m["type"] == "tool":
                messages.append(ToolMessage(**m))
            elif m["type"] == "system":
                messages.append(SystemMessage(**m))
        return cls(messages=messages)

    @classmethod
    def get_tool_result_path(cls):
        path = Path.cwd() / "tool_results"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _find_system_message(self, messages: List[Union[AIMessage, HumanMessage, ToolMessage, SystemMessage]]):
        for i in range(len(messages)):
            if isinstance(messages[i], SystemMessage):
                return i
        return -1

    def count_token(self):
        if self.tail is not None:
            content = [m.content for m in self.tail]
        else:
            content = [m.content for m in self]
        merged = "\n".join(str(item) for item in content)
        return self.calculate_tokens(merged)

    def calculate_tokens(self, content):
        return len(self.encoder.encode(str(content)))
        
        
    def append(self, message: Union[AIMessage, HumanMessage, ToolMessage, SystemMessage]):
        if self.root is not None:
            tool_hide_rules = self.root.tool_hide_rules
        else:
            tool_hide_rules = self.tool_hide_rules
            
        thread_hide_rules = []
        auto_tool_hide_rules = None
        
        if tool_hide_rules is not None:
            thread_hide_rules = [rule for rule in tool_hide_rules if isinstance(rule, ToolHideRule)]
        
            auto_tool_hide_rules = None
            for rule in tool_hide_rules:
                if isinstance(rule, AutoToolHideRule):
                    auto_tool_hide_rules = rule
                    break
        
            
        if isinstance(message, ToolMessage) and tool_hide_rules is not None:
            name = message.name
            match = False
            tool_hide_rule = None
            for rule in thread_hide_rules:
                if rule.name == name:
                    match = True
                    tool_hide_rule = rule
                    break
            if match:
                assert tool_hide_rule is not None
                for m in reversed(self):
                    if isinstance(m, ToolMessage) and m.name == name:
                        self.save_tool_result(m)
                        m.content = tool_hide_rule.message + f"\n tool call id {m.tool_call_id}. use the ID to retrive this tool result using collapsed_tool_result"
                        break
                        
        if auto_tool_hide_rules is not None:
            total_tokens = self.count_token()
            if total_tokens >= auto_tool_hide_rules.token_limit:
                if auto_tool_hide_rules.per_tool_token_limit is not None:
                    per_tool_token_limit = auto_tool_hide_rules.per_tool_token_limit
                    for m in reversed(self):
                        if isinstance(m, ToolMessage) and self.calculate_tokens(m.content) > per_tool_token_limit:
                            self.save_tool_result(m)
                            m.content = f"This tool call result has been collapsed due to token size constraints.\n tool call id {m.tool_call_id}. use the ID to retrive this tool result using collapsed_tool_result"
                else:
                    per_tool_token_limit = 8_000
                    for m in reversed(self):
                        if isinstance(m, ToolMessage) and self.calculate_tokens(m.content) > per_tool_token_limit:
                            self.save_tool_result(m)
                            m.content = f"This tool call result has been collapsed due to token size constraints.\n tool call id {m.tool_call_id}. use the ID to retrive this tool result using collapsed_tool_result"

                        
        token_usuage = self.count_token()
        if self.compression_token_limit is not None and token_usuage > self.compression_token_limit and self.agent is not None and self.compression_prompt is not None:
            self.messages.append(HumanMessage(self.compression_prompt))
            compression_report = self.agent.invoke(self, self_append=False).content
            self.messages.pop()
            
            new_thread = self.__copy__()
            self.child = new_thread
            new_thread.parent = self
            root = self.root if self.root is not None else self
            new_thread.root = root
            root.tail = new_thread

            new_thread.messages = []
            if len(root) > 0 and isinstance(root[0], SystemMessage):
                new_thread.append(root[0])
            new_thread.append(HumanMessage(compression_report)) 
            self = new_thread
        elif token_usuage + self.calculate_tokens(content=message.content) > self.compression_token_limit:
            self.messages.append(message)
            m = self[-1]
            self.save_tool_result(m)
            m.content = f"This tool call result has been collapsed due to token size constraints.\n tool call id {m.tool_call_id}. use the ID to retrive this tool result using collapsed_tool_result"
        else:
            self.messages.append(message)

    def attach(self, path: Union[str, Path], msg: Optional[str] = None):

        if isinstance(path, str):
            path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        content = []
        if msg is not None:
            content.append({"type": "text", "text": msg})
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{encode_image(path)}"},
            }
        )

        self.append(
            HumanMessage(
                content=content
            )
        )

    def _format_json_with_structured(self, data: dict, level: Optional[int] = 0) -> str:
        NEWLINE = "\n"
        SPACE = " "*4
        COL = ":"
        content = ""
        for key, val in data.items():
            if isinstance(val, dict):
                level += 1
                content += NEWLINE + SPACE*level + str(key) + COL
                content += self._format_json_with_structured(val, level=level)
                level -= 1
            else:
                content += NEWLINE + SPACE*level + str(key) + COL
                lines = str(val).split(NEWLINE)
                for line in lines:
                    content += NEWLINE + SPACE*level + line
            content += NEWLINE
        return content

    def save_tool_result(self, message: ToolMessage) -> bool:
        try:
            content = message.content
            if isinstance(content, dict):
                content = self._format_json_with_structured(content)
            else:
                content = str(content)
            with open(self.path / str(message.tool_call_id), "w", encoding="utf-8") as f:
                f.write(content)
            return True
        except:
            return False

    def count(self):
        counts = {
            "depth":0,
            "system":0, 
            "human":0,
            "ai":0,
            "tool":0
        }
        if self.root is not None:
            thread = self.root
        else:
            thread = self
        depth = 0
        if isinstance(thread[0], SystemMessage):
            counts["system"]=1
        while True:
            for m in thread:
                if isinstance(m, AIMessage):
                    counts["ai"]+=1
                elif isinstance(m, HumanMessage):
                    counts["human"]+=1
                elif isinstance(m, ToolMessage):
                    counts["tool"]+=1
                else:
                    pass
            if thread.child is None:
                break
            else:
                thread = thread.child
                depth += 1
        counts["depth"] = depth
        return counts

    def model_dump(self):
        return [m.model_dump() for m in self]


    def __ror__(self, other: Union[AIMessage, HumanMessage, ToolMessage, SystemMessage]):
        if self.tail is not None:
            self.tail.append(other)
        else:
            self.append(other)

    def __str__(self):
        counts = self.count()
        return json.dumps(counts)

    def __repr__(self):
        counts = self.count()
        return json.dumps(counts)

    def __iter__(self):
        if self.tail is not None:
            for msg in self.tail.messages:
                yield msg
        else:
            for msg in self.messages:
                yield msg
                
    def __getitem__(self, index):
        return self.messages[index]

    def __len__(self):
        return len(self.messages)

    def __setitem__(self, index, value):
        self.messages[index] = value

    def __copy__(self):
        new_instance = Thread()
        return new_instance