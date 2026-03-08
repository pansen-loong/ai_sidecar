import pymysql

conn = pymysql.connect(host="127.0.0.1", port=33307, user="root", password="root", database="ry-cb", cursorclass=pymysql.cursors.DictCursor)
with conn.cursor() as cur:
    print("--- Route Counts ---")
    cur.execute("SELECT route_code_snapshot as route, COUNT(*) as cnt FROM cb_order GROUP BY route")
    for r in cur.fetchall(): print(r)

    print("\n--- Charge AR vs AP ---")
    cur.execute("SELECT side, SUM(total_amount) as amt FROM cb_charge GROUP BY side")
    for r in cur.fetchall(): print(r)

    print("\n--- Client Order & Revenue ---")
    cur.execute("""
        SELECT c.client_name, COUNT(o.order_id) as order_count, SUM(ch.total_amount) as revenue 
        FROM cb_order o 
        LEFT JOIN cb_client c ON o.client_id = c.client_id
        LEFT JOIN cb_charge ch ON o.order_id = ch.biz_id AND ch.biz_type='ORDER' AND ch.side='AR'
        GROUP BY c.client_name
    """)
    for r in cur.fetchall(): print(r)
