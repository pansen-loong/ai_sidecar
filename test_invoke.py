import asyncio
from app.agents.pricing_agent import PricingAgent
from app.agents.logistics_agent import LogisticsAgent
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
import json

async def main():
    print("Running via agent.invoke()")
    agent = PricingAgent()
    res = await agent.invoke("请帮我查一下 SEA-LAX-FAST 航线的底价，并给我一个对外报价模板，我打算赚一点点运费。")
    print("Invoke Output:", repr(res["output"]))
    
if __name__ == "__main__":
    asyncio.run(main())
