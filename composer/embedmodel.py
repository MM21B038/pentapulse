"""
Embedding Model
"""

from typing import Optional
from langchain_openai import OpenAIEmbeddings
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_ollama import OllamaEmbeddings
from pydantic import SecretStr
from composer.enum import LLMProvider


class EmbedModel:
    """
    Embed Model Implementation
    """
    def __init__(self,
        provider: LLMProvider,
        model: str,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
    ):
        self.provider = provider
        self.model = model
        self.base_url = base_url
        self.api_key = SecretStr(api_key) if api_key is not None else None

    def connect(self):
        """
        connecting with the model provider
        """

        if self.provider == LLMProvider.OPENAI:
            return OpenAIEmbeddings(
                model=self.model,
                api_key=self.api_key,
            )
        if self.provider == LLMProvider.OPENAI_COMPATIBLE:
            return OpenAIEmbeddings(
                model=self.model,
                base_url=self.base_url,
                api_key=self.api_key,
            )
        if self.provider == LLMProvider.OPEN_ROUTER:
            return OpenAIEmbeddings(
                model=self.model,
                base_url="https://openrouter.ai/api/v1",
                api_key=self.api_key,
            )

        if self.provider == LLMProvider.GOOGLE:
            return GoogleGenerativeAIEmbeddings(
                model=self.model,
                api_key=self.api_key
            )

        if self.provider == LLMProvider.OLLAMA:
            return OllamaEmbeddings(
                model=self.model
            )
        raise ValueError(f"Unsupported provider: {self.provider}")
