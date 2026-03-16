import os
from typing import Dict, List, Optional

import matplotlib.pyplot as plt

from app.services.db_service import DBService


def _build_static_url(path: str, base_url: Optional[str] = None) -> str:
    relative = "/" + path.lstrip("/")
    if not base_url:
        return relative
    return f"{base_url.rstrip('/')}{relative}"


def _save_chart(fig, path: str, charts: List[Dict], key: str, title: str, base_url: Optional[str]):
    plt.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)
    charts.append(
        {
            "key": key,
            "title": title,
            "path": path,
            "url": _build_static_url(path, base_url),
        }
    )


def build_financial_dashboard(base_url: Optional[str] = None) -> Dict:
    """Build frontend-friendly finance dashboard data."""
    data = DBService.get_financial_summary()

    try:
        os.makedirs("static", exist_ok=True)
        from matplotlib.font_manager import FontProperties

        font_path = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
        has_cjk_font = os.path.exists(font_path)
        my_font = FontProperties(fname=font_path) if has_cjk_font else None
        if has_cjk_font:
            plt.rcParams["font.sans-serif"] = [
                "Noto Sans CJK SC",
                "Noto Sans CJK TC",
                "Noto Sans CJK HK",
                "Noto Sans CJK KR",
                "Noto Sans CJK JP",
                "DejaVu Sans",
                "SimHei",
                "WenQuanYi Micro Hei",
            ]
        else:
            plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "SimHei", "WenQuanYi Micro Hei"]

        plt.rcParams["axes.unicode_minus"] = False

        charts: List[Dict] = []
        client_financials = data.get("client_financials", [])
        route_financials = data.get("route_financials", [])
        clients = [str(item.get("client_name") or "Unknown")[:8] for item in client_financials]
        revenues = [float(item.get("revenue") or 0) for item in client_financials]
        profits = [float(item.get("gross_profit") or 0) for item in client_financials]
        counts = [float(item.get("order_count") or 0) for item in client_financials]

        if clients:
            fig, ax1 = plt.subplots(figsize=(8, 5))
            sizes = [max(100, revenue / 20) for revenue in revenues]
            ax1.scatter(counts, revenues, s=sizes, alpha=0.65, c=profits, cmap="viridis")
            ax1.set_title("Customer Profiling / 客户价值画像", fontproperties=my_font if has_cjk_font else None)
            ax1.set_xlabel("Order Frequency / 订单频次", fontproperties=my_font if has_cjk_font else None)
            ax1.set_ylabel("Revenue Contribution / 营收贡献 (元)", fontproperties=my_font if has_cjk_font else None)
            for idx, txt in enumerate(clients):
                ax1.annotate(txt, (counts[idx], revenues[idx]), fontproperties=my_font if has_cjk_font else None, fontsize=9)
            _save_chart(fig, "static/chart_customer_profiling.png", charts, "customer_profiling", "客户价值画像", base_url)

            fig, ax4 = plt.subplots(figsize=(8, 5))
            ax4.bar(clients, counts, color="royalblue", alpha=0.8)
            ax4.set_title("Client Orders Distribution / 客户单量对比", fontproperties=my_font if has_cjk_font else None)
            ax4.set_xlabel("Clients / 客户名称", fontproperties=my_font if has_cjk_font else None)
            ax4.set_ylabel("Quantity / 单量", fontproperties=my_font if has_cjk_font else None)
            ax4.tick_params(axis="x", rotation=45)
            if has_cjk_font:
                for label in ax4.get_xticklabels():
                    label.set_fontproperties(my_font)
            _save_chart(fig, "static/chart_client_orders.png", charts, "client_orders", "客户单量对比", base_url)

            fig, ax5 = plt.subplots(figsize=(8, 5))
            ax5.bar(clients, profits, color=["#2ca02c" if value >= 0 else "#d62728" for value in profits], alpha=0.85)
            ax5.set_title("Client Profitability / 客户毛利对比", fontproperties=my_font if has_cjk_font else None)
            ax5.set_xlabel("Clients / 客户名称", fontproperties=my_font if has_cjk_font else None)
            ax5.set_ylabel("Gross Profit / 毛利 (元)", fontproperties=my_font if has_cjk_font else None)
            ax5.tick_params(axis="x", rotation=45)
            if has_cjk_font:
                for label in ax5.get_xticklabels():
                    label.set_fontproperties(my_font)
            _save_chart(fig, "static/chart_client_profit.png", charts, "client_profit", "客户毛利对比", base_url)

        routes = [str(item.get("route") or "Unknown") for item in route_financials]
        weights = [float(item.get("total_weight_kg") or 0) / 1000.0 for item in route_financials]
        volumes = [float(item.get("total_volume_cbm") or 0) for item in route_financials]
        route_profits = [float(item.get("gross_profit") or 0) for item in route_financials]

        if routes:
            import numpy as np

            fig, ax2 = plt.subplots(figsize=(8, 5))
            y_pos = np.arange(len(routes))
            height = 0.35
            ax2.barh(y_pos - height / 2, weights, height, align="center", color="coral", label="Weight(Ton)")
            ax2.barh(y_pos + height / 2, volumes, height, align="center", color="lightseagreen", label="Volume(CBM)")
            ax2.set_yticks(y_pos)
            ax2.set_yticklabels(routes, fontproperties=my_font if has_cjk_font else None)
            ax2.set_title("Throughput & Hot Routes / 路线吞吐量与货量流向", fontproperties=my_font if has_cjk_font else None)
            ax2.set_xlabel("Metrics / 指标数值", fontproperties=my_font if has_cjk_font else None)
            ax2.legend()
            _save_chart(fig, "static/chart_route_throughput.png", charts, "route_throughput", "路线吞吐量与货量流向", base_url)

            fig, ax6 = plt.subplots(figsize=(8, 5))
            ax6.bar(routes, route_profits, color=["#1f77b4" if value >= 0 else "#d62728" for value in route_profits], alpha=0.85)
            ax6.set_title("Route Profitability / 路线毛利对比", fontproperties=my_font if has_cjk_font else None)
            ax6.set_xlabel("Routes / 航线", fontproperties=my_font if has_cjk_font else None)
            ax6.set_ylabel("Gross Profit / 毛利 (元)", fontproperties=my_font if has_cjk_font else None)
            ax6.tick_params(axis="x", rotation=30)
            if has_cjk_font:
                for label in ax6.get_xticklabels():
                    label.set_fontproperties(my_font)
            _save_chart(fig, "static/chart_route_profit.png", charts, "route_profit", "路线毛利对比", base_url)

        overview = data.get("overview", {})
        paid = float(overview.get("total_paid_revenue") or 0)
        unpaid = float(overview.get("total_unpaid_revenue") or 0)
        if paid > 0 or unpaid > 0:
            fig, ax3 = plt.subplots(figsize=(8, 5))
            labels = [f"Paid (Safe)\n¥{paid}", f"Unpaid (Risk)\n¥{unpaid}"]
            sizes_pie = [paid, unpaid]
            colors = ["#66b3ff", "#ff9999"]
            pie_kwargs = {}
            if has_cjk_font:
                pie_kwargs["textprops"] = {"fontproperties": my_font}
            ax3.pie(sizes_pie, labels=labels, colors=colors, autopct="%1.1f%%", startangle=90, **pie_kwargs)
            ax3.set_title("AR Health Status / 应收账款健康分布", fontproperties=my_font if has_cjk_font else None)
            _save_chart(fig, "static/chart_ar_health.png", charts, "ar_health", "应收账款健康分布", base_url)

        total_revenue = float(overview.get("total_revenue") or 0)
        total_cost = float(overview.get("total_cost") or 0)
        gross_profit = float(overview.get("gross_profit") or 0)
        if total_revenue > 0 or total_cost > 0:
            fig, ax7 = plt.subplots(figsize=(8, 5))
            metrics = [total_revenue, total_cost, gross_profit]
            labels = ["Revenue / 营收", "Cost / 成本", "Profit / 毛利"]
            colors = ["#4f46e5", "#f59e0b", "#10b981" if gross_profit >= 0 else "#ef4444"]
            ax7.bar(labels, metrics, color=colors, alpha=0.88)
            ax7.set_title("Revenue vs Cost / 收入成本对比", fontproperties=my_font if has_cjk_font else None)
            ax7.set_ylabel("Amount / 金额 (元)", fontproperties=my_font if has_cjk_font else None)
            if has_cjk_font:
                for label in ax7.get_xticklabels():
                    label.set_fontproperties(my_font)
            _save_chart(fig, "static/chart_revenue_cost.png", charts, "revenue_cost", "收入成本对比", base_url)

        data["charts"] = charts
        data["chart_urls"] = [chart["url"] for chart in charts]
        data["summary"] = {
            "client_count": len(client_financials),
            "route_count": len(route_financials),
            "paid_revenue": paid,
            "unpaid_revenue": unpaid,
            "total_revenue": total_revenue,
            "total_cost": total_cost,
            "gross_profit": gross_profit,
            "gross_margin_pct": float(overview.get("gross_margin_pct") or 0),
            "chart_count": len(charts),
        }
    except Exception as e:
        data["chart_error"] = str(e)
        data.setdefault("charts", [])
        data.setdefault("chart_urls", [])
        overview = data.get("overview", {})
        data["summary"] = {
            "client_count": len(data.get("client_financials", [])),
            "route_count": len(data.get("route_financials", [])),
            "paid_revenue": overview.get("total_paid_revenue", 0.0),
            "unpaid_revenue": overview.get("total_unpaid_revenue", 0.0),
            "total_revenue": overview.get("total_revenue", 0.0),
            "total_cost": overview.get("total_cost", 0.0),
            "gross_profit": overview.get("gross_profit", 0.0),
            "gross_margin_pct": overview.get("gross_margin_pct", 0.0),
            "chart_count": 0,
        }

    return data
