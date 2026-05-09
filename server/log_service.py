import time
import uuid
import hmac
import hashlib
import json
import logging
import httpx
import asyncio
from datetime import datetime

logger = logging.getLogger(__name__)

LOG_URL = "https://nayuyu.top/api/service/log"
LOG_SECRET = "a0bb336a2ceed578f2ec970c24346e85dd3bdcc319128ce5f1d8fbcd4f43d9f2"
LOG_SOURCE = "life-simulator"
LOG_SLUG = "log"


def _make_sign(timestamp: str, nonce: str, slug: str, body: str) -> str:
    raw = timestamp + nonce + slug + body
    return hmac.new(LOG_SECRET.encode(), raw.encode(), hashlib.sha256).hexdigest()


async def send_log(message: str, level: str = "info", data: dict = None):
    try:
        ts = str(int(time.time() * 1000))
        nonce = uuid.uuid4().hex[:16]
        body = json.dumps({
            "source": LOG_SOURCE,
            "level": level,
            "message": message,
            "data": data,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }, ensure_ascii=False, separators=(',', ':'))

        sign = _make_sign(ts, nonce, LOG_SLUG, body)
        headers = {
            "Content-Type": "application/json",
            "X-Timestamp": ts,
            "X-Nonce": nonce,
            "X-Api-Slug": LOG_SLUG,
            "X-Sign": sign,
        }

        logger.info(f"[verifySign] ts={ts} nonce={nonce} slug={LOG_SLUG} body={body} sign={sign}")

        async with httpx.AsyncClient(timeout=5) as client:
            await client.post(LOG_URL, content=body, headers=headers)
    except Exception:
        pass


def log_sync(message: str, level: str = "info", data: dict = None):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.ensure_future(send_log(message, level, data))
        else:
            loop.run_until_complete(send_log(message, level, data))
    except Exception:
        pass
