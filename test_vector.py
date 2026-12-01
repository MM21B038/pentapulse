"""
testing composer Vector module
"""

import os
import asyncio
from dotenv import load_dotenv
from langchain_core.documents import Document
from composer import EmbedModel, Vector
from composer.enum import LLMProvider

load_dotenv()

async def main():
    """
    main func
    """
    llm = EmbedModel(
        provider=LLMProvider(os.getenv("PROVIDER", "ollama")),
        model=os.getenv("EMBS", "qwen3-embedding:0.6b"),
    )

    vec = Vector(model=llm, dim=32)

    data1 = (
        "Manav Gupta, age 24, salaried"
        "Jay jain, age 23"
        "Jaydeep, not salaried"
    )

    data2 = " testing similar to manav gupta user details like age"

    emb = await vec.aembed([Document(page_content=data1), Document(page_content=data2)])
    print(emb)

if __name__ == "__main__":
    asyncio.run(main())
