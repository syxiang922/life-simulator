import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))
from database import engine
from sqlalchemy import text

conn = engine.connect()
conn.execute(text("ALTER TABLE events ADD COLUMN era VARCHAR(30) DEFAULT 'era:2020s'"))
conn.commit()
conn.close()
print("Added era column to events table")
