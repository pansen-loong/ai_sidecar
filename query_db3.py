import pymysql

conn = pymysql.connect(host="127.0.0.1", port=33307, user="root", password="root", database="ry-cb", cursorclass=pymysql.cursors.DictCursor)
with conn.cursor() as cur:
    print("--- AP Data ---")
    cur.execute("SELECT * FROM cb_charge WHERE side='AP' LIMIT 5")
    for r in cur.fetchall(): print(r)
    
    print("\n--- Orders info ---")
    cur.execute("SELECT o.create_time, o.total_actual_weight_kg, o.total_volume_cbm FROM cb_order o LIMIT 5")
    for r in cur.fetchall(): print(r)
