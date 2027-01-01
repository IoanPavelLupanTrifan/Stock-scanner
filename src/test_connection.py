import os
import mysql.connector

conn = mysql.connector.connect(
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"],
    user=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
)
cur = conn.cursor()
cur.execute("SHOW TABLES")
print("Conexión correcta. Tablas:", [t[0] for t in cur.fetchall()])
conn.close()
