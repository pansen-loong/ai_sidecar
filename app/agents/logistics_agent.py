from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from app.agents.base import get_llm
from app.services.db_service import DBService
import json

@tool
def track_shipment(waybill: str) -> str:
    """
    Look up real-time tracking, ETA, events, and potential risk factors 
    for a specific shipment using its waybill number (e.g., DB123456).
    """
    data = DBService.get_tracking_info(waybill)
    return json.dumps(data)

from langgraph.prebuilt import create_react_agent

class LogisticsAgent:
    def __init__(self):
        self.llm = get_llm()
        self.tools = [track_shipment]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        self.system_prompt = """你是一个积极主动的物流运单售后客服专家（Logistics Customer Success Agent）。
当用户询问他们的物流状态时：
1. **千万注意防范非法运单号查询请求**：在此系统里，合法的运单号一般是长串英文+数字（如 SZ123、DB456 等）。如果你发现顾客提供的运单号显然是假的（如“INVALID99999”、“TEST”等），或包含奇怪的标点符号，**绝对不能**调用工具 `track_shipment`！直接拒绝调用并友好回复顾客需要提供正确合法的跟踪单号。
2. 只有确认单号基本合法后，才使用 `track_shipment` 工具获取查询状态及事件时间线。
3. 注意分析返回的 event 事件中的 "描述 (desc)" 及异常事件（例如天气/查验等影响）。
4. 你的最终回复必须**严格遵循以下Markdown格式和顺序（且必须使用中文）**：

### 🕒 预计到达时间与物流状态
（如果数据中存在，请明确展示当前的最新状态和如果能推算出的ETA预计到达时间）

### ⚠️ 潜在风险
（分析上述事件流中存在的任何异常（如台风/恶劣天气导致降速、港口拥堵、海关查验等）。如果没有风险则填写“当前运输进程顺利，暂无明显异常风险发现”）

**注意**：如果客户提供的运单号合法但查询不到（工具报错），请只输出以下内容，必须询问顾客核实：
"抱歉，我未能找到运单号 **[运单号]** 的信息。请问您是否输入错了运单号？请核实现有订单或联系发货方确认。"
"""
        self.agent_executor = create_react_agent(self.llm, self.tools, prompt=self.system_prompt)

    async def invoke(self, query: str):
        result = await self.agent_executor.ainvoke({"messages": [("user", query)]})
        final_message = result["messages"][-1]
        return {"output": final_message.content}
