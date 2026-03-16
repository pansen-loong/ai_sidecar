import os
from datetime import datetime, timedelta
from typing import Any, Dict, List

import pymysql
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", 33307))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "root")
DB_NAME = os.getenv("DB_NAME", "ry-cb")


TRACKING_ETA_OFFSETS = {
    'DELIVERED': timedelta(hours=0),
    'OUT_FOR_DELIVERY': timedelta(hours=8),
    'CUSTOMS_RELEASED': timedelta(days=1),
    'ARRIVE_PORT': timedelta(days=2),
    'DEPART': timedelta(days=5),
    'LOADED': timedelta(days=6),
    'MANIFEST': timedelta(days=7),
    'PICKED': timedelta(days=8),
}

RISK_RULES = [
    ('查验', '海关查验，清关时效可能拉长'),
    ('海关', '涉及海关处理节点，需关注是否出现额外补料'),
    ('weather', '天气扰动可能影响航程或派送时效'),
    ('台风', '天气风险较高，运输节奏可能受影响'),
    ('delay', '轨迹显示有延误关键词，建议主动告知客户'),
    ('延误', '轨迹描述出现延误信号，建议提前沟通客户预期'),
    ('拥堵', '港口/仓库拥堵可能导致提柜或派送延迟'),
    ('hold', '货件存在挂起迹象，建议排查清关或地址问题'),
]


def get_connection():
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
    )


class DBService:
    @staticmethod
    def _to_float(value: Any) -> float:
        return float(value) if value not in (None, '') else 0.0

    @staticmethod
    def _format_datetime(value: Any) -> str | None:
        if not value:
            return None
        if isinstance(value, datetime):
            return value.strftime('%Y-%m-%d %H:%M:%S')
        return str(value)

    @staticmethod
    def _build_risk_flags(events: List[Dict[str, Any]]) -> List[str]:
        flags: List[str] = []
        for event in events:
            haystack = f"{event.get('event_code', '')} {event.get('desc', '')} {event.get('location', '')}".lower()
            for keyword, message in RISK_RULES:
                if keyword.lower() in haystack and message not in flags:
                    flags.append(message)
        return flags

    @staticmethod
    def _risk_level_from_flags(flags: List[str]) -> str:
        if len(flags) >= 2:
            return 'high'
        if len(flags) == 1:
            return 'medium'
        return 'low'

    @classmethod
    def get_pricing_data(cls, route: str) -> Dict:
        """Fuzzy match route and return price config plus simple pricing benchmark."""
        try:
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    sql = "SELECT * FROM cb_route WHERE route_code LIKE %s OR route_name LIKE %s LIMIT 1"
                    like_route = f"%{route}%"
                    cursor.execute(sql, (like_route, like_route))
                    result = cursor.fetchone()
                    if not result:
                        return {"error": f"Route '{route}' not found in database."}

                    return {
                        "matched_route": result["route_code"],
                        "route_name": result["route_name"],
                        "config": result["config_json"],
                        "internal_cost": {
                            "20GP": 1800,
                            "40HQ": 2500,
                            "LCL_per_cbm": 90,
                            "LCL_per_kg": 2.5,
                        },
                        "competitor_price": {
                            "20GP": 2000,
                            "40HQ": 2800,
                            "LCL_per_cbm": 120,
                            "LCL_per_kg": 3.0,
                        },
                    }
        except Exception as e:
            return {"error": str(e)}

    @classmethod
    def get_tracking_info(cls, waybill_number: str) -> Dict:
        try:
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    sql = """
                        SELECT *
                        FROM cb_tracking_event
                        WHERE waybill_no = %s AND del_flag='0'
                        ORDER BY event_time ASC, seq_no ASC
                    """
                    cursor.execute(sql, (waybill_number,))
                    events = cursor.fetchall()
                    if not events:
                        return {"error": f"Waybill '{waybill_number}' not found."}

                    latest_event = events[-1]
                    mapped_events = []
                    for event in events:
                        mapped_events.append(
                            {
                                "date": cls._format_datetime(event.get("event_time")),
                                "location": event.get("location"),
                                "desc": event.get("description"),
                                "event_code": event.get("event_code"),
                            }
                        )

                    latest_code = str(latest_event.get("event_code") or '').upper()
                    latest_time = latest_event.get("event_time")
                    eta_value = None
                    if latest_time and latest_code in TRACKING_ETA_OFFSETS:
                        eta_value = latest_time + TRACKING_ETA_OFFSETS[latest_code]

                    risk_flags = cls._build_risk_flags(mapped_events)
                    if latest_code in {'PICKED', 'MANIFEST'} and '当前货件仍处于前置操作阶段，建议关注是否按计划装柜/出运。' not in risk_flags:
                        risk_flags.append('当前货件仍处于前置操作阶段，建议关注是否按计划装柜/出运。')

                    if latest_code == 'DELIVERED':
                        risk_flags = []

                    return {
                        "status": latest_code or latest_event.get("event_name") or 'UNKNOWN',
                        "waybill_no": waybill_number,
                        "events": mapped_events,
                        "eta": cls._format_datetime(eta_value),
                        "risk_level": cls._risk_level_from_flags(risk_flags),
                        "risk_flags": risk_flags,
                        "latest_event": {
                            "date": cls._format_datetime(latest_event.get("event_time")),
                            "location": latest_event.get("location"),
                            "desc": latest_event.get("description"),
                            "event_code": latest_code,
                        },
                    }
        except Exception as e:
            return {"error": str(e)}

    @classmethod
    def get_financial_summary(cls) -> Dict:
        try:
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT
                            SUM(CASE WHEN side='AR' AND pay_status='PAID' THEN total_amount ELSE 0 END) AS total_paid_revenue,
                            SUM(CASE WHEN side='AR' AND pay_status='UNPAID' THEN total_amount ELSE 0 END) AS total_unpaid_revenue,
                            SUM(CASE WHEN side='AR' THEN total_amount ELSE 0 END) AS total_revenue,
                            SUM(CASE WHEN side='AP' AND pay_status='PAID' THEN total_amount ELSE 0 END) AS total_paid_cost,
                            SUM(CASE WHEN side='AP' AND pay_status='UNPAID' THEN total_amount ELSE 0 END) AS total_unpaid_cost,
                            SUM(CASE WHEN side='AP' THEN total_amount ELSE 0 END) AS total_cost,
                            SUM(CASE WHEN side='AR' AND pay_status='PARTIAL' THEN paid_amount ELSE 0 END) AS partially_paid_revenue,
                            SUM(CASE WHEN side='AP' AND pay_status='PARTIAL' THEN paid_amount ELSE 0 END) AS partially_paid_cost
                        FROM cb_charge
                        WHERE biz_type='ORDER' AND is_current='1' AND del_flag='0'
                        """
                    )
                    overview_raw = cursor.fetchone() or {}

                    total_revenue = cls._to_float(overview_raw.get('total_revenue'))
                    total_cost = cls._to_float(overview_raw.get('total_cost'))
                    gross_profit = total_revenue - total_cost
                    gross_margin = round((gross_profit / total_revenue) * 100, 2) if total_revenue else 0.0

                    cursor.execute(
                        """
                        SELECT
                            c.client_name,
                            MAX(o.create_time) AS last_order_time,
                            COUNT(o.order_id) AS order_count,
                            SUM(COALESCE(ar.total_amount, 0)) AS revenue,
                            SUM(COALESCE(ap.total_amount, 0)) AS cost,
                            SUM(COALESCE(ar.total_amount, 0) - COALESCE(ap.total_amount, 0)) AS gross_profit,
                            SUM(CASE WHEN COALESCE(ar.pay_status, '')='UNPAID' THEN COALESCE(ar.total_amount, 0) ELSE 0 END) AS unpaid_revenue,
                            SUM(CASE WHEN COALESCE(ap.pay_status, '')='UNPAID' THEN COALESCE(ap.total_amount, 0) ELSE 0 END) AS unpaid_cost
                        FROM cb_order o
                        LEFT JOIN cb_client c ON o.client_id = c.client_id
                        LEFT JOIN cb_charge ar ON o.order_id = ar.biz_id AND ar.biz_type='ORDER' AND ar.side='AR' AND ar.is_current='1' AND ar.del_flag='0'
                        LEFT JOIN cb_charge ap ON o.order_id = ap.biz_id AND ap.biz_type='ORDER' AND ap.side='AP' AND ap.is_current='1' AND ap.del_flag='0'
                        WHERE o.del_flag='0'
                        GROUP BY c.client_id, c.client_name
                        ORDER BY revenue DESC, gross_profit DESC
                        """
                    )
                    client_financials = []
                    for row in cursor.fetchall():
                        revenue = cls._to_float(row.get('revenue'))
                        cost = cls._to_float(row.get('cost'))
                        profit = cls._to_float(row.get('gross_profit'))
                        client_financials.append(
                            {
                                "client_name": row.get("client_name") or 'Unknown',
                                "last_order_time": cls._format_datetime(row.get("last_order_time")),
                                "order_count": row.get("order_count") or 0,
                                "revenue": revenue,
                                "cost": cost,
                                "gross_profit": profit,
                                "gross_margin_pct": round((profit / revenue) * 100, 2) if revenue else 0.0,
                                "unpaid_revenue": cls._to_float(row.get('unpaid_revenue')),
                                "unpaid_cost": cls._to_float(row.get('unpaid_cost')),
                            }
                        )

                    cursor.execute(
                        """
                        SELECT
                            o.route_code_snapshot AS route_name,
                            COUNT(*) AS order_count,
                            SUM(COALESCE(o.estimate_total_weight_kg, 0)) AS total_weight_kg,
                            SUM(COALESCE(o.estimate_total_volume_cbm, 0)) AS total_volume_cbm,
                            SUM(COALESCE(ar.total_amount, 0)) AS revenue,
                            SUM(COALESCE(ap.total_amount, 0)) AS cost,
                            SUM(COALESCE(ar.total_amount, 0) - COALESCE(ap.total_amount, 0)) AS gross_profit
                        FROM cb_order o
                        LEFT JOIN cb_charge ar ON o.order_id = ar.biz_id AND ar.biz_type='ORDER' AND ar.side='AR' AND ar.is_current='1' AND ar.del_flag='0'
                        LEFT JOIN cb_charge ap ON o.order_id = ap.biz_id AND ap.biz_type='ORDER' AND ap.side='AP' AND ap.is_current='1' AND ap.del_flag='0'
                        WHERE o.route_code_snapshot IS NOT NULL AND o.del_flag='0'
                        GROUP BY o.route_code_snapshot
                        ORDER BY gross_profit DESC, revenue DESC
                        """
                    )
                    route_financials = []
                    for row in cursor.fetchall():
                        revenue = cls._to_float(row.get('revenue'))
                        cost = cls._to_float(row.get('cost'))
                        profit = cls._to_float(row.get('gross_profit'))
                        route_financials.append(
                            {
                                "route": row.get("route_name"),
                                "order_count": row.get("order_count") or 0,
                                "total_weight_kg": cls._to_float(row.get("total_weight_kg")),
                                "total_volume_cbm": cls._to_float(row.get("total_volume_cbm")),
                                "revenue": revenue,
                                "cost": cost,
                                "gross_profit": profit,
                                "gross_margin_pct": round((profit / revenue) * 100, 2) if revenue else 0.0,
                            }
                        )

                    route_stats = [
                        {
                            "route": row["route"],
                            "order_count": row["order_count"],
                            "total_weight_kg": row["total_weight_kg"],
                            "total_volume_cbm": row["total_volume_cbm"],
                        }
                        for row in route_financials
                    ]

                    missing_data = []
                    if total_cost <= 0:
                        missing_data.append(
                            '当前数据库虽已存在应付账款结构，但有效 AP/Cost 数据仍不足，成本、毛利与利润分析可能偏弱，请继续补充供应商成本与对账数据。'
                        )

            return {
                "overview": {
                    "total_paid_revenue": cls._to_float(overview_raw.get('total_paid_revenue')),
                    "total_unpaid_revenue": cls._to_float(overview_raw.get('total_unpaid_revenue')),
                    "total_revenue": total_revenue,
                    "total_paid_cost": cls._to_float(overview_raw.get('total_paid_cost')),
                    "total_unpaid_cost": cls._to_float(overview_raw.get('total_unpaid_cost')),
                    "total_cost": total_cost,
                    "gross_profit": gross_profit,
                    "gross_margin_pct": gross_margin,
                    "partially_paid_revenue": cls._to_float(overview_raw.get('partially_paid_revenue')),
                    "partially_paid_cost": cls._to_float(overview_raw.get('partially_paid_cost')),
                },
                "client_orders": [
                    {
                        "client_name": item["client_name"],
                        "last_order_time": item["last_order_time"],
                        "order_count": item["order_count"],
                        "revenue": item["revenue"],
                    }
                    for item in client_financials
                ],
                "client_financials": client_financials,
                "route_distribution": route_stats,
                "route_financials": route_financials,
                "missing_data": missing_data,
            }
        except Exception as e:
            return {"error": str(e)}

    @classmethod
    def get_outstanding_invoices(cls) -> List[Dict]:
        try:
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT c.charge_id, c.biz_id AS order_id, c.total_amount, c.currency, o.client_id, cl.client_name
                        FROM cb_charge c
                        LEFT JOIN cb_order o ON c.biz_id = o.order_id AND c.biz_type='ORDER'
                        LEFT JOIN cb_client cl ON o.client_id = cl.client_id
                        WHERE c.side='AR' AND c.pay_status='UNPAID' AND c.is_current='1' AND c.del_flag='0'
                        ORDER BY c.total_amount DESC, c.charge_id DESC
                        """
                    )
                    results = cursor.fetchall()

                    return [
                        {
                            "charge_id": row["charge_id"],
                            "order_id": row["order_id"],
                            "client_name": row["client_name"] or 'Unknown',
                            "amount_due": cls._to_float(row["total_amount"]),
                            "currency": row["currency"],
                            "status": 'Overdue',
                        }
                        for row in results
                    ]
        except Exception as e:
            print(f"DB Error: {e}")
            return []

    @classmethod
    def get_order_finance_ledger(cls, order_id: int | str) -> Dict:
        try:
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT
                            o.order_id,
                            o.client_ref_no,
                            o.route_code_snapshot,
                            o.status AS order_status,
                            c.client_name
                        FROM cb_order o
                        LEFT JOIN cb_client c ON o.client_id = c.client_id
                        WHERE o.order_id = %s AND o.del_flag='0'
                        LIMIT 1
                        """,
                        (order_id,),
                    )
                    order = cursor.fetchone()
                    if not order:
                        return {"error": f"Order '{order_id}' not found."}

                    cursor.execute(
                        """
                        SELECT
                            ch.charge_id,
                            ch.side,
                            ch.biz_id AS order_id,
                            ch.vendor_id,
                            v.vendor_name,
                            ch.price_type,
                            ch.version_no,
                            ch.is_current,
                            ch.currency,
                            ch.total_amount,
                            ch.status,
                            ch.pay_status,
                            ch.paid_amount,
                            ch.paid_time,
                            ch.source,
                            ch.external_reason,
                            ch.internal_remark,
                            ch.create_time
                        FROM cb_charge ch
                        LEFT JOIN cb_vendor v ON ch.vendor_id = v.vendor_id
                        WHERE ch.biz_type='ORDER' AND ch.biz_id=%s AND ch.is_current='1' AND ch.del_flag='0'
                        ORDER BY ch.side ASC, ch.charge_id ASC
                        """,
                        (order_id,),
                    )
                    charge_rows = cursor.fetchall()

                    ar_charges = []
                    ap_charges = []
                    for row in charge_rows:
                        item = {
                            "charge_id": row.get('charge_id'),
                            "order_id": row.get('order_id'),
                            "side": row.get('side'),
                            "vendor_id": row.get('vendor_id'),
                            "vendor_name": row.get('vendor_name'),
                            "price_type": row.get('price_type'),
                            "version_no": row.get('version_no'),
                            "currency": row.get('currency') or 'CNY',
                            "total_amount": cls._to_float(row.get('total_amount')),
                            "status": row.get('status'),
                            "pay_status": row.get('pay_status'),
                            "paid_amount": cls._to_float(row.get('paid_amount')),
                            "paid_time": cls._format_datetime(row.get('paid_time')),
                            "source": row.get('source'),
                            "reason": row.get('external_reason') or row.get('internal_remark'),
                            "create_time": cls._format_datetime(row.get('create_time')),
                        }
                        if row.get('side') == 'AR':
                            ar_charges.append(item)
                        else:
                            ap_charges.append(item)

                    ar_total = sum(item['total_amount'] for item in ar_charges)
                    ap_total = sum(item['total_amount'] for item in ap_charges)
                    unpaid_ar = sum(item['total_amount'] for item in ar_charges if str(item.get('pay_status') or '').upper() == 'UNPAID')
                    unpaid_ap = sum(item['total_amount'] for item in ap_charges if str(item.get('pay_status') or '').upper() == 'UNPAID')
                    gross_profit = ar_total - ap_total
                    gross_margin = round((gross_profit / ar_total) * 100, 2) if ar_total else 0.0

                    return {
                        "order_id": order.get('order_id'),
                        "client_name": order.get('client_name') or 'Unknown',
                        "client_ref_no": order.get('client_ref_no'),
                        "route": order.get('route_code_snapshot'),
                        "order_status": order.get('order_status'),
                        "totals": {
                            "ar_total": round(ar_total, 2),
                            "ap_total": round(ap_total, 2),
                            "unpaid_ar": round(unpaid_ar, 2),
                            "unpaid_ap": round(unpaid_ap, 2),
                            "gross_profit": round(gross_profit, 2),
                            "gross_margin_pct": gross_margin,
                        },
                        "ar_charges": ar_charges,
                        "ap_charges": ap_charges,
                    }
        except Exception as e:
            return {"error": str(e)}
