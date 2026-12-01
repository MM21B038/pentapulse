"""
LLM Provider Settings
"""

from typing import Optional
from langchain_openai import ChatOpenAI
from langchain_openrouter import ChatOpenRouter
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from pydantic import SecretStr
from composer.enum import LLMProvider


class LLM:
    """
    LLM provider settings
    """
    def __init__(
        self,
        provider: LLMProvider,
        model: str,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        reasoning: Optional[bool] = False,
    ):
        self.provider = provider
        self.model = model
        self.base_url = base_url
        self.api_key = SecretStr(api_key) if api_key is not None else None
        self.reasoning = reasoning

    def connect(self):
        """
        Connecting with provider
        """

        if self.provider == LLMProvider.OPENAI:
            return ChatOpenAI(
                model=self.model,
                api_key=self.api_key,
                reasoning=self.reasoning
            )
        if self.provider == LLMProvider.OPENAI_COMPATIBLE:
            return ChatOpenAI(
                model=self.model,
                base_url=self.base_url,
                api_key=self.api_key,
                reasoning=self.reasoning
            )
        if self.provider == LLMProvider.OPEN_ROUTER:
            return ChatOpenRouter(
                model=self.model,
                api_key=self.api_key,
                reasoning=self.reasoning
            )
        if self.provider == LLMProvider.GOOGLE:
            return ChatGoogleGenerativeAI(
                model=self.model,
                google_api_key=self.api_key,
                reasoning=self.reasoning
            )
        if self.provider == LLMProvider.OLLAMA:
            return ChatOllama(
                model=self.model,
                reasoning=self.reasoning
            )
        raise ValueError(f"Unsupported provider: {self.provider}")
