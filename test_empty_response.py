import asyncio
from app.agents.pricing_agent import PricingAgent
from app.agents.logistics_agent import LogisticsAgent
from langchain_core.messages import SystemMessage, HumanMessage, ToolMessage
import json

async def main():
    agent = PricingAgent()
    query = '请帮我查一下 SEA-LAX-FAST 航线的底价，并给我一个对外报价模板，我打算赚一点点运费。'
    messages = [SystemMessage(content=agent.system_prompt), HumanMessage(content=query)]
    response = await agent.llm_with_tools.ainvoke(messages)
    print('First step tool_calls:', response.tool_calls)
    if response.tool_calls:
        messages.append(response)
        tc = response.tool_calls[0]
        res = agent.tools[0].invoke(tc['args'])
        messages.append(ToolMessage(tool_call_id=tc['id'], content=str(res)))
        final = await agent.llm_with_tools.ainvoke(messages)
        print('Final content:', repr(final.content))
        print('Final tool_calls:', final.tool_calls)

if __name__ == "__main__":
    asyncio.run(main())
