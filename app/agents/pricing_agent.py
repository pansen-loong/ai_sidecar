from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from app.agents.base import get_llm
from app.services.db_service import DBService
import json

@tool
def get_route_pricing(route: str) -> str:
    """
    Look up pricing for a specific logistics route. 
    Use this to get internal costs, competitor prices for 20GP, 40HQ and LCL (per kg) tiers.
    """
    data = DBService.get_pricing_data(route)
    return json.dumps(data)

from langgraph.prebuilt import create_react_agent

class PricingAgent:
    def __init__(self):
        self.llm = get_llm()
        self.tools = [get_route_pricing]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        self.system_prompt = """你是一个专业的物流计价策略专家（Pricing Strategist）。
当用户询问某条航线的价格时：
1. 请必须使用 `get_route_pricing` 工具来获取内部成本和同行价格数据。
2. 分析 20GP/40HQ 或 LCL 的散货内部成本与同行竞争者价格差距。
3. 你的最终回答必须**严格遵循以下Markdown格式和顺序（且必须使用中文）**：

### 📊 同行报价与市场对比
(在此列出查到的同行如同行船司的报价对比)

### 🚢 集装箱与散货价格方案
(结合我们的内部成本，按装载方式 20GP / 40HQ / LCL 散货等档位，分别单独列出我们“提供给客人的实收报价”和“内部利润空间”)

### 💡 建议结论与策略
(给出如果是你，你会主推哪种货柜/散装方案，明确采取的加价或降价防守动作)

### 🔍 策略原因解释
(解释为什么推荐上面的策略，结合比价或者成本说服力的论点)"""
        # Build stateful agent flow
        self.agent_executor = create_react_agent(self.llm, self.tools, prompt=self.system_prompt)

    async def invoke(self, query: str):
        result = await self.agent_executor.ainvoke({"messages": [("user", query)]})
        # agent_executor returns all messages in dict under 'messages'
        final_message = result["messages"][-1]
        return {"output": final_message.content}
