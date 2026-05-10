import json
import logging
from datetime import datetime
from redis_client import r_set, r_get, r_hset, r_hget, r_hincrby, r_hgetall, r_lpush, r_lrange

logger = logging.getLogger(__name__)

STATS_DEATH_CAUSE = "stats:death:cause"
STATS_JOB_DIST = "stats:job:distribution"
STATS_AGE_DIST = "stats:age:distribution"
STATS_WORLD_DIST = "stats:world:distribution"
DIARY_KEY = "diary"


def record_death_cause(cause):
    try:
        from redis_client import get_redis
        r = get_redis()
        r.hincrby(STATS_DEATH_CAUSE, cause, 1)
    except Exception as e:
        logger.warning(f"Failed to record death cause: {e}")


def record_job(job_title):
    try:
        from redis_client import get_redis
        r = get_redis()
        r.hincrby(STATS_JOB_DIST, job_title, 1)
    except Exception as e:
        logger.warning(f"Failed to record job: {e}")


def record_age_at_death(age):
    try:
        from redis_client import get_redis
        r = get_redis()
        bucket = f"{(age // 10) * 10}s"
        r.hincrby(STATS_AGE_DIST, bucket, 1)
    except Exception as e:
        logger.warning(f"Failed to record age: {e}")


def record_world_played(world):
    try:
        from redis_client import get_redis
        r = get_redis()
        r.hincrby(STATS_WORLD_DIST, world, 1)
    except Exception as e:
        logger.warning(f"Failed to record world: {e}")


def get_all_stats():
    try:
        death_causes = r_hgetall(STATS_DEATH_CAUSE)
        job_dist = r_hgetall(STATS_JOB_DIST)
        age_dist = r_hgetall(STATS_AGE_DIST)
        world_dist = r_hgetall(STATS_WORLD_DIST)
        return {
            "death_causes": death_causes,
            "job_distribution": job_dist,
            "age_distribution": age_dist,
            "world_distribution": world_dist,
        }
    except Exception as e:
        logger.warning(f"Failed to get stats: {e}")
        return {}


def save_diary_entry(player_id, age, entry_text):
    key = f"{DIARY_KEY}:{player_id}"
    entry = {
        "age": age,
        "text": entry_text,
        "timestamp": datetime.now().isoformat(),
    }
    r_lpush(key, json.dumps(entry, ensure_ascii=False))
    return entry


def get_diary_entries(player_id, limit=100):
    key = f"{DIARY_KEY}:{player_id}"
    entries_raw = r_lrange(key, 0, limit - 1)
    entries = []
    for raw in entries_raw:
        try:
            entries.append(json.loads(raw))
        except (json.JSONDecodeError, TypeError):
            pass
    return entries


def get_diary_highlights(player_id, count=5):
    entries = get_diary_entries(player_id, limit=50)
    if len(entries) <= count:
        return entries

    scored = []
    for entry in entries:
        text = entry.get("text", "")
        score = 0
        highlight_keywords = ["开心", "激动", "幸福", "成功", "第一", "结婚", "出生",
                              "后悔", "悲伤", "失去", "绝望", "痛苦", "遗憾",
                              "惊讶", "震撼", "意外", "命运", "转折"]
        for kw in highlight_keywords:
            if kw in text:
                score += 2
        scored.append((score, entry))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [entry for _, entry in scored[:count]]


def generate_deathbed_review(player_id):
    highlights = get_diary_highlights(player_id, count=5)
    if not highlights:
        return "你的一生如白驹过隙，来不及回忆便已结束。"

    lines = []
    for h in highlights:
        age = h.get("age", "?")
        text = h.get("text", "")
        lines.append(f"{age}岁那年，{text}")

    review = "你的一生在眼前闪过...\n\n"
    review += "\n".join(f"· {line}" for line in lines)
    review += "\n\n这一切，都结束了。"
    return review
