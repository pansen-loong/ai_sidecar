import os
import pymysql
from typing import Dict, List
from dotenv import load_dotenv

load_dotenv()

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("DB_PORT", 33307))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "root")
DB_NAME = os.getenv("DB_NAME", "ry-cb")

def get_connection():
    return pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

class DBService:
    @classmethod
    def get_pricing_data(cls, route: str) -> Dict:
        """Fuzzy match route and return price config."""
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
                            "LCL_per_kg": 2.5
                        },
                        "competitor_price": {
                            "20GP": 2000,
                            "40HQ": 2800,
                            "LCL_per_cbm": 120,
                            "LCL_per_kg": 3.0
                        }
                    }
        except Exception as e:
            return {"error": str(e)}

    @classmethod
    def get_tracking_info(cls, waybill_number: str) -> Dict:
        try:
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    sql = "SELECT * FROM cb_tracking_event WHERE waybill_no = %s ORDER BY seq_no ASC"
                    cursor.execute(sql, (waybill_number,))
                    events = cursor.fetchall()
                    if not events:
                        return {"error": f"Waybill '{waybill_number}' not found."}
                    
                    latest_event = events[-1]
                    status = latest_event["event_code"] # e.g. PICKED, DEPART
                    
                    # Transform events datetime to string
                    mapped_events = []
                    for e in events:
                        mapped_events.append({
                            "date": str(e["event_time"]),
                            "location": e["location"],
                            "desc": e["description"],
                            "event_code": e["event_code"]
                        })

                    return {
                        "status": status,
                        "waybill_no": waybill_number,
                        "events": mapped_events,
                    }
        except Exception as e:
            return {"error": str(e)}

    @classmethod
    def get_financial_summary(cls) -> Dict:
        try:
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    # Overall AR total revenue and unpaid
                    cursor.execute("SELECT sum(total_amount) as total_rev FROM cb_charge WHERE side='AR' and pay_status='PAID'")
                    rev_result = cursor.fetchone()
                    total_rev = float(rev_result['total_rev']) if rev_result and rev_result['total_rev'] else 0.0
                    
                    cursor.execute("SELECT sum(total_amount) as total_unpaid FROM cb_charge WHERE side='AR' and pay_status='UNPAID'")
                    unpaid_result = cursor.fetchone()
                    total_unpaid = float(unpaid_result['total_unpaid']) if unpaid_result and unpaid_result['total_unpaid'] else 0.0

                    # Orders count & Revenue by client
                    cursor.execute('''
                        SELECT c.client_name, 
                               MAX(o.create_time) as last_order_time,
                               COUNT(o.order_id) as order_count, 
                               SUM(ch.total_amount) as revenue
                        FROM cb_order o
                        LEFT JOIN cb_client c ON o.client_id = c.client_id
                        LEFT JOIN cb_charge ch ON o.order_id = ch.biz_id AND ch.biz_type='ORDER' AND ch.side='AR'
                        GROUP BY c.client_id, c.client_name
                    ''')
                    client_stats_raw = cursor.fetchall()
                    client_stats = []
                    for row in client_stats_raw:
                        client_stats.append({
                            "client_name": row["client_name"],
                            "last_order_time": str(row["last_order_time"]) if row.get("last_order_time") else None,
                            "order_count": row["order_count"],
                            "revenue": float(row["revenue"]) if row.get("revenue") else 0.0
                        })

                    # Route popularity with weight & volume
                    cursor.execute('''
                        SELECT route_code_snapshot as route_name, 
                               COUNT(*) as order_count,
                               SUM(estimate_total_weight_kg) as total_weight_kg,
                               SUM(estimate_total_volume_cbm) as total_volume_cbm
                        FROM cb_order 
                        WHERE route_code_snapshot IS NOT NULL
                        GROUP BY route_code_snapshot
                    ''')
                    route_stats_raw = cursor.fetchall()
                    route_stats = []
                    for row in route_stats_raw:
                        route_stats.append({
                            "route": row["route_name"],
                            "order_count": row["order_count"],
                            "total_weight_kg": float(row["total_weight_kg"]) if row.get("total_weight_kg") else 0.0,
                            "total_volume_cbm": float(row["total_volume_cbm"]) if row.get("total_volume_cbm") else 0.0
                        })

                    # Check if AP data exists for missing data warning
                    cursor.execute("SELECT COUNT(*) as ap_count FROM cb_charge WHERE side='AP'")
                    ap_result = cursor.fetchone()
                    has_ap_data = ap_result and ap_result['ap_count'] > 0
                    
                    missing_data = []
                    if not has_ap_data:
                        missing_data.append("当前数据库“cb_charge”等核心表仅支持了应收账款（AR/Revenue）的数据查询，完全缺失应付账款（AP/Cost）模块数据。因此系统未能呈现真实的漏斗分析和成本瀑布图。建议尽快补全底层成本核算系统模块的数据上传或建立 API 数据对接。")

            return {
                "overview": {
                    "total_paid_revenue": total_rev,
                    "total_unpaid_revenue": total_unpaid,
                },
                "client_orders": client_stats,
                "route_distribution": route_stats,
                "missing_data": missing_data
            }
        except Exception as e:
            return {"error": str(e)}

    @classmethod
    def get_outstanding_invoices(cls) -> List[Dict]:
        try:
            with get_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute('''
                        SELECT c.charge_id, c.biz_id as order_id, c.total_amount, c.currency, o.client_id, cl.client_name
                        FROM cb_charge c
                        LEFT JOIN cb_order o ON c.biz_id = o.order_id AND c.biz_type='ORDER'
                        LEFT JOIN cb_client cl ON o.client_id = cl.client_id
                        WHERE c.side='AR' AND c.pay_status='UNPAID'
                    ''')
                    results = cursor.fetchall()
                    
                    outstanding = []
                    for r in results:
                        outstanding.append({
                            "charge_id": r["charge_id"],
                            "order_id": r["order_id"],
                            "client_name": r["client_name"] or "Unknown",
                            "amount_due": float(r["total_amount"]),
                            "currency": r["currency"],
                            "status": "Overdue" # Or 'UNPAID'
                        })
                    return outstanding
        except Exception as e:
            print(f"DB Error: {e}")
            return []
