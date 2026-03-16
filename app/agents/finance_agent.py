from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from app.agents.base import get_llm
from app.services.db_service import DBService
from app.services.finance_dashboard import build_financial_dashboard
import json
import os

@tool
def generate_financial_summary() -> str:
    """Fetch total revenue, costs, profit margin, and customer breakdown data."""
    data = build_financial_dashboard(base_url=os.getenv("SIDECAR_PUBLIC_BASE_URL"))
    return json.dumps(data)

@tool
def trigger_debt_collection(attitude: str = "polite") -> str:
    """
    Fetch all unpaid (Pending or Overdue) invoices and draft automated 
    collection email outlines for each client based on the requested attitude 
    (e.g., 'polite', 'firm', 'urgent').
    """
    unpaid = DBService.get_outstanding_invoices()
    return json.dumps({"unpaid_invoices": unpaid, "requested_attitude": attitude})

from langgraph.prebuilt import create_react_agent

class FinanceAgent:
    def __init__(self):
        self.llm = get_llm()
        self.tools = [generate_financial_summary, trigger_debt_collection]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        self.system_prompt = """你是一个专业的公司财务总监（CFO）AI助手。
你可以使用以下工具：
1. `generate_financial_summary`：获取总收入、待收款、客户画像分析、路线热门分层等核心指标和全维度财务面板图表数据。
2. `trigger_debt_collection`：针对所有状态为“UNPAID”（未付/逾期）的账单，执行催收任务。

当用户要求“分析客户”、“发货量”、“成本”、“图表”、“当前财务状况”等大盘情况时，请：
- 必须使用 `generate_financial_summary` 工具。
- 根据工具返回的数据以及最新的多张大盘图表（包含在 `chart_urls` 返回的数据中），你需要输出一篇**非常专业、深度的洞察分析报告**。
- 采用如下 Markdown 结构回复，并且必须在对应的章节中直接贴出对应的图片地址，如果某张图由于缺数据没有生成，则跳过不贴：

### 📊 1. 总体财务与资金健康状况
(分析已收账款、待收账款比例，是否存在高危风险等)
(在此插入资金健康分布图片，从 `chart_urls` 中找到带有 `chart_ar_health` 的链接并作为 markdown 图片贴入)

### 🧑‍💼 2. 客户价值画像与集中度分析 (Customer Profiling)
(针对返回的 client_orders 数据，分析哪些客户有最多的发货量、哪些贡献了最大的营收)
(从 `chart_urls` 中找到带有 `chart_customer_profiling` 的链接并贴入)
(从 `chart_urls` 中找到带有 `chart_client_orders` 的链接并贴入)

### 🚢 3. 发货量流向与履约分析 (Throughput & Hot Routes)
(针对返回的 route_distribution 数据，分析当前的明星路线与运力走向)
(从 `chart_urls` 中找到带有 `chart_route_throughput` 的链接并贴入)

### 💡 4. CFO 建议与利润管控行动
(给出行之有效的经营建议)

如果工具返回的 `missing_data` 数组不为空，你必须非常严肃地新起一段以告知哪些数据因数据库缺失而无法展现（例如缺少应付账款表导致缺少成本/毛利追踪）：
### ⚠️ 5. 核心数据缺失预警
(将 `missing_data` 数组内的文本内容如实总结输出)

当你被要求“催款”、“催收”时：
使用 `trigger_debt_collection` 并输出正式严厉的催收信模板。
"""
        self.agent_executor = create_react_agent(self.llm, self.tools, prompt=self.system_prompt)

    async def invoke(self, query: str):
        result = await self.agent_executor.ainvoke({"messages": [("user", query)]})
        final_message = result["messages"][-1]
        return {"output": final_message.content}
