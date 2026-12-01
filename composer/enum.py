from enum import Enum

class LLMProvider(Enum):
    OPENAI = "openai"
    OPENAI_COMPATIBLE = "openai-compatible"
    OPEN_ROUTER = "open-router"
    GOOGLE = "google"
    OLLAMA = "ollama"

class ServerTransport(Enum):
    STDIO = "stdio"
    HTTP = "http"