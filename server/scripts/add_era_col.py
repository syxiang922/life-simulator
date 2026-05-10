import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql
from config import settings

conn = pymysql.connect(
    host=settings.DB_HOST, port=settings.DB_PORT,
    user=settings.DB_USER, password=settings.DB_PASS,
    database=settings.DB_NAME, charset="utf8mb4"
)
cursor = conn.cursor()

try:
    cursor.execute("ALTER TABLE events ADD COLUMN era VARCHAR(30) DEFAULT 'era:2020s'")
    conn.commit()
    print("Added era column to events")
except pymysql.err.OperationalError as e:
    if 'Duplicate' in str(e):
        print("era column already exists")
    else:
        raise

cursor.close()
conn.close()
