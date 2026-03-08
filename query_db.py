import pymysql

conn = pymysql.connect(host="127.0.0.1", port=33307, user="root", password="root", database="ry-cb", cursorclass=pymysql.cursors.DictCursor)
with conn.cursor() as cur:
    print("--- cb_order schema ---")
    cur.execute("SHOW COLUMNS FROM cb_order")
    for r in cur.fetchall(): print(r["Field"])
    print("\n--- cb_charge schema ---")
    cur.execute("SHOW COLUMNS FROM cb_charge")
    for r in cur.fetchall(): print(r["Field"])
