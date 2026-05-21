import logging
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

logging.basicConfig(level=logging.DEBUG, format="%(asctime)s %(levelname)s [%(name)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")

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
