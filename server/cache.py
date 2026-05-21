import logging
from data.event_data import ALL_EVENTS

logger = logging.getLogger(__name__)

_event_cache = {}
_talent_cache = {}


def load_all_data():
    """加载所有数据（从Python数据文件）"""
    logger.info("All data loaded")


def get_all_events(world):
    events = list(ALL_EVENTS.get(world, []))
    try:
        from database import SessionLocal
        from models.game import Event
        db = SessionLocal()
        try:
            rows = db.query(Event).filter(Event.world == world, Event.is_active == 1).all()
            for r in rows:
                events.append({
                    "id": r.event_id or str(r.id), "title": r.title,
                    "content": r.content or getattr(r, "description", ""),
                    "tags": r.tags or [], "type": r.type or "choice",
                    "choices": r.choices or [],
                    "attr_changes": r.attr_changes or [],
                    "money_changes": r.money_changes or [],
                    "state_changes": r.state_changes or [],
                    "trigger_weight": r.trigger_weight or 100,
                    "requires": r.requires or [],
                    "excludes": r.excludes or [],
                    "age_min": r.age_min, "age_max": r.age_max,
                    "rarity": r.rarity or "common",
                })
        finally:
            db.close()
    except Exception:
        pass
    return events


def get_event_by_id(world, event_id):
    """根据ID获取事件"""
    events = ALL_EVENTS.get(world, [])
    for event in events:
        if event.get("id") == event_id:
            return event
    return None


def update_event_in_redis(event_id, event_data):
    """更新事件缓存"""
    _event_cache[event_id] = event_data


def update_talent_in_redis(talent_id, talent_data):
    """更新天赋缓存"""
    _talent_cache[talent_id] = talent_data


def r_hset(key, field, value):
    """哈希表设置（内存存储）"""
    if key not in _event_cache:
        _event_cache[key] = {}
    if isinstance(_event_cache[key], dict):
        _event_cache[key][field] = value
    else:
        _event_cache[key] = {field: value}


def r_hget(key, field):
    """哈希表获取（内存存储）"""
    data = _event_cache.get(key)
    if data and isinstance(data, dict):
        return data.get(field)
    return None


def r_hgetall(key):
    """哈希表获取全部（内存存储）"""
    data = _event_cache.get(key)
    if data and isinstance(data, dict):
        return data
    return {}


def r_delete(key):
    """删除键（内存存储）"""
    _event_cache.pop(key, None)


def r_hdel(key, field):
    """哈希表删除字段（内存存储）"""
    data = _event_cache.get(key)
    if data and isinstance(data, dict):
        data.pop(field, None)


_online_players = {}
_leaderboard = {}


def set_player_online(game_id, player_data):
    _online_players[game_id] = player_data


def get_player_online(game_id):
    return _online_players.get(game_id)


def remove_player_offline(game_id):
    _online_players.pop(game_id, None)


def get_all_online_players():
    return dict(_online_players)


def update_leaderboard(world, nickname, score):
    if world not in _leaderboard:
        _leaderboard[world] = []
    entries = _leaderboard[world]
    for entry in entries:
        if entry.get("nickname") == nickname:
            if score > entry.get("score", 0):
                entry["score"] = score
            return
    entries.append({"nickname": nickname, "score": score})
    entries.sort(key=lambda x: x["score"], reverse=True)
    _leaderboard[world] = entries[:100]


def get_leaderboard(world, limit=50):
    entries = _leaderboard.get(world, [])
    return entries[:limit]
