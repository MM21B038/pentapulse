"""
testing composer Parser module
"""

import os
import asyncio
from typing import List, Union, Optional
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage
from composer import LLM, Parser, Thread
from composer.enum import LLMProvider

load_dotenv()

class User(BaseModel):
    """
    User Details
    """
    name: str = Field(..., description="Name of the Person")
    age: Optional[int] = Field(..., description="Age of the Person if provided")
    salaried: Union[bool, None] = Field(..., description="was the Person salaried or not or donot have the info then none")

class Users(BaseModel):
    """
    List of all users
    """
    users: List[User] = Field(..., description="list of User details")
    
async def main():
    """
    main func
    """
    llm = LLM(
        provider=LLMProvider(os.getenv("PROVIDER", "ollama")),
        model=os.getenv("LLM", "gemma4:12b"),
        reasoning=False
    )

    data = (
        "Manav Gupta, age 24, salaried"
        "Jay jain, age 23"
        "Jaydeep, not salaried"
    )
    thread = Thread()
    thread.append(
        HumanMessage(
            data
        )
    )


    parser = Parser(model=llm, response_schema=Users)
    response = await parser.ainvoke(thread=thread)
    print(response)

if __name__ == "__main__":
    asyncio.run(main())
