import json
import logging
import random
from redis_client import r_hset, r_hgetall, r_hget, r_set, r_get, r_zadd, r_delete, r_exists
from data.talent_data import ALL_TALENTS, TALENT_GRADES, AGE_GROUPS
from data.event_data import ALL_EVENTS

logger = logging.getLogger(__name__)

TALENT_KEY = "talents"
EVENT_KEY = "events"
LEADERBOARD_KEY = "leaderboard"
PLAYER_ONLINE_KEY = "players:online"
PLAYER_STATE_KEY = "players:state"


def load_all_to_redis():
    _load_events()
    _load_talents()
    try:
        from systems.world_system import init_world_year
        init_world_year()
    except Exception as e:
        logger.warning(f"World year init failed: {e}")
    try:
        from systems.economy import refresh_daily_shop
        refresh_daily_shop()
    except Exception as e:
        logger.warning(f"Shop init failed: {e}")
    logger.info("All data loaded into Redis")


def _load_events():
    loaded_from_db = False
    try:
        from database import SessionLocal
        from models.event import Event
        db = SessionLocal()
        rows = db.query(Event).filter(Event.is_active == 1).all()
        db.close()
        if rows:
            for row in rows:
                redis_key = f"{EVENT_KEY}:{row.world}"
                event_dict = _event_row_to_dict(row)
                r_hset(redis_key, str(row.id), event_dict)
            loaded_from_db = True
            logger.info(f"Events loaded from MySQL ({len(rows)} rows)")
    except Exception as e:
        logger.warning(f"MySQL event load failed: {e}")

    if not loaded_from_db:
        _load_events_from_py()

    logger.info("Events loaded into Redis")


def _event_row_to_dict(row):
    return {
        "id": str(row.id),
        "title": row.title,
        "content": row.description,
        "tags": row.tags or [],
        "type": "choice",
        "choices": row.choices or [],
        "attr_changes": row.attr_changes or [],
        "money_changes": row.money_changes or [],
        "state_changes": row.state_changes or [],
        "requires": row.requires or [],
        "excludes": row.excludes or [],
        "rarity": row.rarity or "common",
        "era": getattr(row, "era", "era:2020s") or "era:2020s",
        "trigger_weight": getattr(row, "trigger_weight", 100) or 100,
    }


def _load_events_from_py():
    from data.event_data import ALL_EVENTS
    for world, events in ALL_EVENTS.items():
        for event in events:
            redis_key = f"{EVENT_KEY}:{world}"
            r_hset(redis_key, event["id"], event)
    logger.info(f"Events loaded from Python data ({sum(len(v) for v in ALL_EVENTS.values())} events)")


def _load_talents():
    try:
        from database import SessionLocal
        from models.event import Talent
        db = SessionLocal()
        rows = db.query(Talent).filter(Talent.is_active == 1).all()
        db.close()
        if rows:
            for row in rows:
                redis_key = f"{TALENT_KEY}:{row.world}"
                field = f"{row.age_group}:{row.polarity}:{row.talent_id}"
                talent_dict = _talent_row_to_dict(row)
                r_hset(redis_key, field, talent_dict)
            logger.info(f"Talents loaded from MySQL ({len(rows)} rows)")
            return
    except Exception as e:
        logger.warning(f"MySQL talent load failed: {e}")

    for world, age_groups in ALL_TALENTS.items():
        for age_group, polarity_groups in age_groups.items():
            for polarity, talents in polarity_groups.items():
                for talent in talents:
                    redis_key = f"{TALENT_KEY}:{world}"
                    field = f"{age_group}:{polarity}:{talent['id']}"
                    r_hset(redis_key, field, talent)
    logger.info("Talents loaded from Python data")


def _talent_row_to_dict(row):
    return {
        "id": row.talent_id,
        "name": row.name,
        "grade": row.grade,
        "desc": row.description,
        "effect": row.effect or {},
        "rarity": row.rarity or 0.1,
        "decay_config": getattr(row, "decay_config", None),
        "slot_weight": getattr(row, "slot_weight", 1.0),
        "is_premium": getattr(row, "is_premium", False),
    }


def get_talents_by_age(world, age, polarity="positive", count=3):
    age_group = _get_age_group(age)
    if not age_group:
        return []

    redis_key = f"{TALENT_KEY}:{world}"
    all_talents = r_hgetall(redis_key)

    candidates = []
    prefix = f"{age_group}:{polarity}:"
    for field, talent in all_talents.items():
        if field.startswith(prefix):
            candidates.append(talent)

    if not candidates:
        return []

    total_weight = sum(t.get("rarity", 0.1) for t in candidates)
    selected = []
    for _ in range(count):
        r_val = random.random() * total_weight
        cumulative = 0
        for t in candidates:
            cumulative += t.get("rarity", 0.1)
            if r_val <= cumulative:
                selected.append(t)
                break
        if not selected or len(selected) <= len(selected) - 1:
            if candidates:
                selected.append(random.choice(candidates))

    return selected[:count]


def get_talent_by_id(world, talent_id):
    redis_key = f"{TALENT_KEY}:{world}"
    all_talents = r_hgetall(redis_key)
    for field, talent in all_talents.items():
        if talent.get("id") == talent_id:
            return talent
    return None


def _get_age_group(age):
    try:
        age = int(age)
    except (TypeError, ValueError):
        age = 0
    if age <= 6:
        return "0-6"
    elif age <= 10:
        return "6-10"
    elif age <= 18:
        return "10-18"
    elif age <= 30:
        return "18-30"
    elif age <= 50:
        return "30-50"
    else:
        return "50+"


def get_all_events(world):
    redis_key = f"{EVENT_KEY}:{world}"
    return list(r_hgetall(redis_key).values())


def get_event_by_id(world, event_id):
    redis_key = f"{EVENT_KEY}:{world}"
    return r_hget(redis_key, event_id)


def update_leaderboard(world, nickname, score):
    r_zadd(f"{LEADERBOARD_KEY}:{world}", {nickname: score})


def get_leaderboard(world, limit=50):
    from redis_client import r_zrevrange
    results = r_zrevrange(f"{LEADERBOARD_KEY}:{world}", 0, limit - 1, withscores=True)
    return [{"nickname": name, "score": int(score)} for name, score in results]


def set_player_online(game_id, player_data):
    r_hset(PLAYER_ONLINE_KEY, game_id, player_data)


def get_player_online(game_id):
    return r_hget(PLAYER_ONLINE_KEY, game_id)


def remove_player_offline(game_id):
    from redis_client import r_hdel
    r_hdel(PLAYER_ONLINE_KEY, game_id)


def get_all_online_players():
    return r_hgetall(PLAYER_ONLINE_KEY)


def set_player_state(game_id, state):
    r_set(f"{PLAYER_STATE_KEY}:{game_id}", state, ex=7200)


def get_player_state(game_id):
    return r_get(f"{PLAYER_STATE_KEY}:{game_id}")


def update_event_in_redis(world, event):
    redis_key = f"{EVENT_KEY}:{world}"
    r_hset(redis_key, event["id"], event)


def update_talent_in_redis(world, age_group, polarity, talent):
    redis_key = f"{TALENT_KEY}:{world}"
    field = f"{age_group}:{polarity}:{talent['id']}"
    r_hset(redis_key, field, talent)
