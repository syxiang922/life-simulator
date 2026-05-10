import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, Base
from routes.game import router as game_router
from routes.admin import router as admin_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        from cache import load_all_to_redis
        load_all_to_redis()
        logging.info("Redis data preloaded successfully")
    except Exception as e:
        logging.warning(f"Redis preload failed (will use fallback): {e}")
    yield


app = FastAPI(title="Life Simulator API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(game_router)
app.include_router(admin_router)


@app.get("/api/health")
async def health():
    from redis_client import get_redis
    redis_ok = False
    try:
        r = get_redis()
        redis_ok = r.ping()
    except Exception:
        pass
    return {"status": "ok", "redis": redis_ok}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=9000, reload=True)
