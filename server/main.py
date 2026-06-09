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

from database import SessionLocal
from models.tag_translation import TagTranslation as _TT
_db = SessionLocal()
if _db.query(_TT).count() == 0:
    _seed = [
        ("single", "单身", "status"), ("married", "已婚", "status"), ("divorced", "离异", "status"),
        ("in_love", "热恋", "status"), ("has_child", "有子女", "status"), ("pregnant", "怀孕", "status"),
        ("in_school", "在校", "status"), ("has_job", "在职", "status"), ("unemployed", "失业", "status"),
        ("retired", "退休", "status"), ("sick", "生病", "status"), ("injured", "受伤", "status"),
        ("dropped_out", "辍学", "status"), ("brave", "勇敢", "status"), ("bullied", "被霸凌", "status"),
        ("tired", "疲惫", "status"), ("gamer", "游戏迷", "status"), ("weak", "体弱", "status"),
        ("lonely", "孤独", "status"), ("rich", "富有", "status"), ("poor", "贫穷", "status"),
        ("popular", "受欢迎", "status"), ("depressed", "抑郁", "status"), ("brave_potential", "勇敢潜质", "status"),
        ("art_potential", "艺术潜质", "status"), ("anxious", "焦虑", "status"), ("careful", "谨慎", "status"),
        ("hardworking", "努力", "status"), ("lazy", "懒散", "status"), ("kind", "善良", "status"),
        ("introverted", "内向", "status"), ("extroverted", "外向", "status"), ("rebellious", "叛逆", "status"),
        ("creative", "有创造力", "status"), ("optimistic", "乐观", "status"), ("pessimistic", "悲观", "status"),
        ("confident", "自信", "status"), ("allergic", "过敏", "status"), ("recovering", "康复中", "status"),
        ("social_butterfly", "社牛", "status"), ("has_friend", "有朋友", "status"), ("crybaby", "爱哭鬼", "status"),
        ("obedient", "乖巧", "status"), ("gamer_potential", "游戏天赋", "status"), ("coding_talent", "编程天赋", "status"),
        ("family_tension", "家庭矛盾", "status"), ("brave_reward", "勇敢奖励", "status"),
        ("has_dance_hobby", "爱跳舞", "status"), ("parental_care", "受父母关爱", "status"),
        ("in_daycare", "托育中", "status"), ("new_friend", "新朋友", "status"),
        ("dance_club", "舞蹈社团", "status"), ("in_academic_club", "学术社团", "status"),
        ("math_competition_focus", "数学竞赛", "status"), ("unbalanced", "发展不均", "status"),
        ("in_research", "研究中", "status"), ("research_beginner", "科研入门", "status"),
        ("sprayed_face", "被喷水", "status"), ("resilient_child", "坚韧小孩", "status"),
        ("brave_kid", "勇敢小孩", "status"), ("bully_victim", "被欺负", "status"),
        ("stood_up", "被放鸽子", "status"), ("defiant", "叛逆", "status"),
        ("campus_notice", "校园知名度", "status"), (":death", "死亡", "status"),
        ("health", "健康", "attr"), ("wealth", "家境", "attr"), ("intelligence", "智慧", "attr"),
        ("appearance", "颜值", "attr"), ("social", "人缘", "attr"), ("money", "金钱", "attr"),
        ("family", "亲情", "attr"), ("strength", "战力", "attr"), ("luck", "气运", "attr"),
        ("happiness", "幸福", "attr"), ("karma", "业力", "other"),
    ]
    for k, z, c in _seed:
        _db.add(_TT(tag_key=k, zh_label=z, category=c))
    _db.commit()
_db.close()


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


@app.get("/api/tags")
async def get_all_tags():
    from database import SessionLocal
    from models.tag_translation import TagTranslation as _TT
    db = SessionLocal()
    try:
        rows = db.query(_TT).all()
        return {"code": 200, "data": {r.tag_key: r.zh_label for r in rows}}
    finally:
        db.close()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=9000, reload=True)
