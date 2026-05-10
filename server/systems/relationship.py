import logging
from datetime import datetime
from redis_client import r_hset, r_hget, r_hgetall, r_set, r_get

logger = logging.getLogger(__name__)

RELATION_KEY = "relation"
RELATION_STATUS = ["stranger", "acquaintance", "friend", "close_friend", "lover", "rival", "enemy"]
INTIMACY_THRESHOLDS = {
    "stranger": (-100, 0),
    "acquaintance": (0, 20),
    "friend": (20, 50),
    "close_friend": (50, 80),
    "lover": (80, 100),
    "rival": (-50, -20),
    "enemy": (-100, -50),
}


def get_relation_key(player_id, npc_id):
    ids = sorted([player_id, npc_id])
    return f"{ids[0]}:{ids[1]}"


def get_relation(player_id, npc_id):
    key = get_relation_key(player_id, npc_id)
    data = r_hget(RELATION_KEY, key)
    if not data:
        return {"intimacy": 0, "status": "stranger", "history": [], "met_at": None}
    return data


def update_relation(player_id, npc_id, delta, event_text=""):
    key = get_relation_key(player_id, npc_id)
    relation = get_relation(player_id, npc_id)

    current = relation.get("intimacy", 0)
    new_val = max(-100, min(100, current + delta))
    relation["intimacy"] = new_val

    status = "stranger"
    if new_val >= 80:
        status = "lover"
    elif new_val >= 50:
        status = "close_friend"
    elif new_val >= 20:
        status = "friend"
    elif new_val >= 0:
        status = "acquaintance"
    elif new_val >= -50:
        status = "rival"
    else:
        status = "enemy"
    relation["status"] = status

    if event_text:
        history = relation.get("history", [])
        history.append({
            "delta": delta,
            "event": event_text[:100],
            "timestamp": datetime.now().isoformat(),
        })
        relation["history"] = history[-20:]

    if not relation.get("met_at"):
        relation["met_at"] = datetime.now().isoformat()

    r_hset(RELATION_KEY, key, relation)
    return relation


def get_relation_trigger(status, intimacy):
    triggers = []

    if intimacy > 80:
        triggers.extend([
            {"type": "marry", "probability": 0.3, "event": "求婚"},
            {"type": "swear_brother", "probability": 0.2, "event": "结拜"},
        ])
    elif intimacy > 50:
        triggers.extend([
            {"type": "help", "probability": 0.4, "event": "互相帮助"},
            {"type": "confide", "probability": 0.3, "event": "倾诉心事"},
        ])
    elif intimacy < -50:
        triggers.extend([
            {"type": "revenge", "probability": 0.3, "event": "复仇"},
            {"type": "betray", "probability": 0.2, "event": "陷害"},
        ])

    return triggers


def check_relation_triggers(player_id, npc_id):
    relation = get_relation(player_id, npc_id)
    status = relation.get("status", "stranger")
    intimacy = relation.get("intimacy", 0)
    triggers = get_relation_trigger(status, intimacy)

    import random
    triggered = []
    for t in triggers:
        if random.random() < t["probability"]:
            triggered.append(t)
    return triggered


def get_all_relationships(player_id):
    all_data = r_hgetall(RELATION_KEY)
    relationships = []
    for key, data in all_data.items():
        parts = key.split(":")
        if player_id in parts:
            other_id = parts[1] if parts[0] == player_id else parts[0]
            relationships.append({
                "npc_id": other_id,
                "intimacy": data.get("intimacy", 0),
                "status": data.get("status", "stranger"),
            })
    return relationships
