from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from app.agents.base import get_llm
from app.services.db_service import DBService
import json
import os
import matplotlib.pyplot as plt

@tool
def generate_financial_summary() -> str:
    """Fetch total revenue, costs, profit margin, and customer breakdown data."""
    data = DBService.get_financial_summary()

    try:
        os.makedirs("static", exist_ok=True)
        # Handle matplotlib missing CJK fonts warning in Linux
        from matplotlib.font_manager import FontProperties
        
        # We checked systems fonts, Noto Sans CJK SC is available
        font_path = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
        if os.path.exists(font_path):
            my_font = FontProperties(fname=font_path)
            plt.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'Noto Sans CJK TC', 'Noto Sans CJK HK', 'Noto Sans CJK KR', 'Noto Sans CJK JP', 'DejaVu Sans', 'SimHei', 'WenQuanYi Micro Hei']
        else:
            plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'SimHei', 'WenQuanYi Micro Hei']
            
        plt.rcParams['axes.unicode_minus'] = False
        
        clients = []
        counts = []
        revenues = []
        # Support both real and test DB formats
        for c in data.get("client_orders", []):
            if isinstance(c, dict) and "client_name" in c and "order_count" in c:
                clients.append(str(c["client_name"] or "Unknown")[:8])
                counts.append(c["order_count"])
                revenues.append(c.get("revenue", 0.0) or 0.0)

        chart_urls = []
        # 1. Customer Profiling (Bubble Chart)
        if clients:
            fig, ax1 = plt.subplots(figsize=(8, 5))
            sizes = [max(100, float(r)/20) for r in revenues]
            ax1.scatter(counts, revenues, s=sizes, alpha=0.6, c=revenues, cmap='viridis')
            ax1.set_title("Customer Profiling / 客户价值画像 (RFX)", fontproperties=my_font if os.path.exists(font_path) else None)
            ax1.set_xlabel("Order Frequency / 订单频次", fontproperties=my_font if os.path.exists(font_path) else None)
            ax1.set_ylabel("Revenue Contribution / 贡献金额 (元)", fontproperties=my_font if os.path.exists(font_path) else None)
            for i, txt in enumerate(clients):
                ax1.annotate(txt, (counts[i], revenues[i]), fontproperties=my_font if os.path.exists(font_path) else None, fontsize=9)
            plt.tight_layout()
            path = "static/chart_customer_profiling.png"
            plt.savefig(path, dpi=120)
            plt.close()
            chart_urls.append("http://127.0.0.1:9090/" + path)

        # 2. Throughput & Efficiency (Route Hotness)
        routes = []
        weights = []
        volumes = []
        for r in data.get("route_distribution", []):
            if r.get("route"):
                routes.append(str(r["route"]))
                weights.append(r.get("total_weight_kg", 0) / 1000.0) # To Tons
                volumes.append(r.get("total_volume_cbm", 0))
                
        if routes:
            import numpy as np
            fig, ax2 = plt.subplots(figsize=(8, 5))
            y_pos = np.arange(len(routes))
            height = 0.35
            ax2.barh(y_pos - height/2, weights, height, align='center', color='coral', label='Weight(Ton)')
            ax2.barh(y_pos + height/2, volumes, height, align='center', color='lightseagreen', label='Volume(CBM)')
            ax2.set_yticks(y_pos)
            ax2.set_yticklabels(routes, fontproperties=my_font if os.path.exists(font_path) else None)
            ax2.set_title("Throughput & Hot Routes / 路线吞吐量与货量流向", fontproperties=my_font if os.path.exists(font_path) else None)
            ax2.set_xlabel("Metrics / 指标数值", fontproperties=my_font if os.path.exists(font_path) else None)
            ax2.legend()
            plt.tight_layout()
            path = "static/chart_route_throughput.png"
            plt.savefig(path, dpi=120)
            plt.close()
            chart_urls.append("http://127.0.0.1:9090/" + path)

        # 3. AR Health Status (Pie Chart)
        ov = data.get("overview", {})
        paid = ov.get("total_paid_revenue", 0.0)
        unpaid = ov.get("total_unpaid_revenue", 0.0)
        if paid > 0 or unpaid > 0:
            fig, ax3 = plt.subplots(figsize=(8, 5))
            labels = [f'Paid (Safe)\n¥{paid}', f'Unpaid (Risk)\n¥{unpaid}']
            sizes_pie = [paid, unpaid]
            colors = ['#66b3ff', '#ff9999']
            ax3.pie(sizes_pie, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90, 
                   textprops={'fontproperties': my_font} if os.path.exists(font_path) else None)
            ax3.set_title("AR Health Status / 资金健康分布", fontproperties=my_font if os.path.exists(font_path) else None)
            plt.tight_layout()
            path = "static/chart_ar_health.png"
            plt.savefig(path, dpi=120)
            plt.close()
            chart_urls.append("http://127.0.0.1:9090/" + path)

        # 4. Old Bar chart of client orders
        if clients:
            fig, ax4 = plt.subplots(figsize=(8, 5))
            ax4.bar(clients, counts, color='royalblue', alpha=0.8)
            ax4.set_title("Client Orders Distribution / 客户单量对比", fontproperties=my_font if os.path.exists(font_path) else None)
            ax4.set_xlabel("Clients / 客户名称", fontproperties=my_font if os.path.exists(font_path) else None)
            ax4.set_ylabel("Quantity / 单量", fontproperties=my_font if os.path.exists(font_path) else None)
            ax4.tick_params(axis='x', rotation=45)
            if os.path.exists(font_path):
                for label in ax4.get_xticklabels():
                    label.set_fontproperties(my_font)
            plt.tight_layout()
            path = "static/chart_client_orders.png"
            plt.savefig(path, dpi=120)
            plt.close()
            chart_urls.append("http://127.0.0.1:9090/" + path)
        
        data["chart_urls"] = chart_urls
    except Exception as e:
        data["chart_error"] = str(e)
        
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
