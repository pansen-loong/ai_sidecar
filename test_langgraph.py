import asyncio
from app.agents.base import get_llm
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
import json

@tool
def get_route_pricing(route: str) -> str:
    """Mock tool"""
    return json.dumps({"price": 100})

async def main():
    llm = get_llm()
    agent = create_react_agent(llm, [get_route_pricing])
    res = await agent.ainvoke({"messages": [("user", "how much is SEA?")]})
    print(res["messages"][-1].content)

if __name__ == "__main__":
    asyncio.run(main())
