import pymysql

conn = pymysql.connect(host="127.0.0.1", port=33307, user="root", password="root", database="ry-cb", cursorclass=pymysql.cursors.DictCursor)
with conn.cursor() as cur:
    print("--- Check volumes ---")
    cur.execute("SELECT o.create_time, o.estimate_total_weight_kg, o.estimate_total_volume_cbm, o.total_actual_weight_kg, o.total_volume_cbm FROM cb_order o WHERE o.estimate_total_weight_kg IS NOT NULL OR o.total_actual_weight_kg IS NOT NULL LIMIT 5")
    for r in cur.fetchall(): print(r)
    
    print("--- Check client data for RFM ---")
    cur.execute("""
        SELECT c.client_name, 
               MAX(o.create_time) as last_order_time,
               COUNT(o.order_id) as order_count,
               SUM(ch.total_amount) as total_revenue
        FROM cb_order o
        LEFT JOIN cb_client c ON o.client_id = c.client_id
        LEFT JOIN cb_charge ch ON o.order_id = ch.biz_id AND ch.biz_type='ORDER' AND ch.side='AR'
        GROUP BY c.client_name
    """)
    for r in cur.fetchall(): print(r)
