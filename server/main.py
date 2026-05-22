import os
import logging
import logging.handlers
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base
from routes.talent import router as talent_router
from routes.play import router as play_router
from routes.query import router as query_router
from routes.economy import router as economy_router
from routes.mainline import router as mainline_router
from routes.admin import router as admin_router

LOG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

LOG_FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
LOG_DATE = "%Y-%m-%d %H:%M:%S"

file_handler = logging.handlers.RotatingFileHandler(
    os.path.join(LOG_DIR, "app.log"),
    maxBytes=10 * 1024 * 1024,
    backupCount=5,
    encoding="utf-8",
)
file_handler.setLevel(logging.WARNING)
file_handler.setFormatter(logging.Formatter(LOG_FORMAT, LOG_DATE))

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.WARNING)
console_handler.setFormatter(logging.Formatter(LOG_FORMAT, LOG_DATE))

logging.basicConfig(
    level=logging.DEBUG,
    format=LOG_FORMAT,
    datefmt=LOG_DATE,
    handlers=[file_handler, console_handler],
)

for noisy in ["httpcore", "httpx", "urllib3", "asyncio"]:
    logging.getLogger(noisy).setLevel(logging.ERROR)

LEVEL_NAMES = {10: "调试", 20: "信息", 30: "警告", 40: "错误", 50: "严重"}
_original_getLevelName = logging.getLevelName

def _cn_level(level):
    if isinstance(level, int):
        return LEVEL_NAMES.get(level, _original_getLevelName(level))
    return level

logging.getLevelName = _cn_level
for lv, name in LEVEL_NAMES.items():
    logging.addLevelName(lv, name)

Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        from cache import load_all_data
        load_all_data()
        logging.info("Data preloaded successfully")
    except Exception as e:
        logging.warning(f"Data preload failed: {e}")
    try:
        from database import SessionLocal
        from models.game import AIConfig
        from config import settings
        db = SessionLocal()
        cfg = db.query(AIConfig).first()
        if cfg:
            settings.AI_ENDPOINT = cfg.endpoint or settings.AI_ENDPOINT
            settings.AI_API_KEY = cfg.api_key or settings.AI_API_KEY
            settings.AI_MODEL = cfg.model or settings.AI_MODEL
            settings.AI_TEMPERATURE = cfg.temperature if cfg.temperature is not None else settings.AI_TEMPERATURE
            settings.AI_MAX_TOKENS = cfg.max_tokens if cfg.max_tokens is not None else settings.AI_MAX_TOKENS
            settings.AI_ENABLE_THINKING = bool(cfg.enable_thinking)
            logging.info("AI config loaded from database")
        db.close()
    except Exception as e:
        logging.warning(f"AI config load from DB failed: {e}")
    yield


app = FastAPI(title="Life Simulator API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(talent_router)
app.include_router(play_router)
app.include_router(query_router)
app.include_router(economy_router)
app.include_router(mainline_router)
app.include_router(admin_router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=9000, reload=True)
