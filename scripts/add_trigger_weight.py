import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))

import pymysql
from config import settings

conn = pymysql.connect(
    host=settings.DB_HOST, port=settings.DB_PORT,
    user=settings.DB_USER, password=settings.DB_PASS,
    database=settings.DB_NAME, charset="utf8mb4"
)
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE events ADD COLUMN trigger_weight INT DEFAULT 100")
    conn.commit()
    print("Added trigger_weight to events")
except pymysql.err.OperationalError as e:
    if 'Duplicate' in str(e):
        print("trigger_weight already exists")
    else:
        print(f"Error: {e}")

cursor.close()
conn.close()
