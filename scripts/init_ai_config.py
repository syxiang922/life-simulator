import sys
sys.path.insert(0, 'server')
from database import engine, Base
from models.game import AIConfig
from sqlalchemy import text

Base.metadata.create_all(bind=engine)
print("Created ai_config table")

# Insert default config if not exists
with engine.connect() as conn:
    r = conn.execute(text("SELECT COUNT(*) FROM ai_config"))
    if r.scalar() == 0:
        conn.execute(text("INSERT INTO ai_config (endpoint, api_key, model, temperature, max_tokens, enable_thinking) VALUES ('https://api.deepseek.com/v1/chat/completions', 'sk-59b823f1c3d545c7ad08d45f0509e3cf', 'deepseek-chat', 0.9, 2000, 0)"))
        conn.commit()
        print("Inserted default AI config")
    else:
        print("AI config already exists")
print("Done")
