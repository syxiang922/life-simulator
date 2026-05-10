import json
import random
import logging
from datetime import datetime
from redis_client import r_set, r_get, r_hset, r_hget, r_hgetall, r_delete, r_hdel

logger = logging.getLogger(__name__)

LEGACY_KEY = "legacy"
KARMA_KEY = "karma"
FAMILY_KEY = "family"

DEATH_REPORT_TEMPLATE = {
    "age": 0,
    "total_assets": 0,
    "highest_achievement": "",
    "death_cause": "",
    "karma": 0,
    "talents": [],
    "nickname": "",
    "score": 0,
}


def save_legacy(player_id, report):
    legacy_data = {
        "age": report.get("age", 0),
        "total_assets": report.get("attrs", {}).get("money", 0),
        "highest_achievement": report.get("ending_title_name", ""),
        "death_cause": report.get("death_cause", "自然死亡"),
        "karma": report.get("karma", 0),
        "talents": report.get("talents", []),
        "nickname": report.get("nickname", ""),
        "score": report.get("score", 0),
        "attrs": report.get("attrs", {}),
        "timestamp": datetime.now().isoformat(),
    }
    r_hset(LEGACY_KEY, player_id, legacy_data)
    return legacy_data


def get_legacy(player_id):
    return r_hget(LEGACY_KEY, player_id)


def get_karma(player_id):
    data = r_hget(KARMA_KEY, player_id)
    if data is not None:
        return data if isinstance(data, (int, float)) else data.get("value", 0)
    return 0


def update_karma(player_id, delta):
    current = get_karma(player_id)
    new_val = current + delta
    r_hset(KARMA_KEY, player_id, {"value": new_val, "updated": datetime.now().isoformat()})
    return new_val


def apply_karma_to_new_game(player_id):
    karma = get_karma(player_id)
    result = {"karma": karma, "ssr_boost": False, "attr_penalty": False}

    if karma > 100:
        result["ssr_boost"] = True
        result["ssr_multiplier"] = 2.0
    elif karma < -100:
        result["attr_penalty"] = True
        result["attr_multiplier"] = 0.5

    return result


def consume_legacy(player_id):
    legacy = get_legacy(player_id)
    if not legacy:
        return None
    r_hdel(LEGACY_KEY, player_id)
    return legacy


def get_inheritance_bonus(legacy_data):
    if not legacy_data:
        return {"money": 0, "talents": [], "karma": 0}

    money = min(legacy_data.get("total_assets", 0) * 0.1, 50000)
    parent_talents = legacy_data.get("talents", [])
    inherited_talents = [t for t in parent_talents if random.random() < 0.5]

    return {
        "money": int(money),
        "talents": inherited_talents[:1],
        "karma": legacy_data.get("karma", 0),
        "parent_attrs": legacy_data.get("attrs", {}),
    }


def save_family_member(surname, player_id, data):
    family_data = r_hget(FAMILY_KEY, surname)
    if not family_data:
        family_data = {"members": {}, "reputation": 0, "founded": datetime.now().isoformat()}
    members = family_data.get("members", {})
    members[player_id] = {
        "nickname": data.get("nickname", ""),
        "score": data.get("score", 0),
        "age": data.get("age", 0),
        "generation": data.get("generation", 1),
    }
    family_data["members"] = members
    r_hset(FAMILY_KEY, surname, family_data)
    return family_data


def update_family_reputation(surname, score_delta):
    family_data = r_hget(FAMILY_KEY, surname)
    if not family_data:
        return
    current = family_data.get("reputation", 0)
    family_data["reputation"] = current + score_delta
    r_hset(FAMILY_KEY, surname, family_data)


def get_family_buff(surname):
    family_data = r_hget(FAMILY_KEY, surname)
    if not family_data:
        return {"reputation": 0, "buff": 0}
    rep = family_data.get("reputation", 0)
    buff = min(rep * 0.01, 0.5)
    return {"reputation": rep, "buff": buff}


def calculate_child_attrs(father_attrs, mother_attrs, world):
    from services.game_service import WORLD_ATTRS, WORLD_TOTAL_POINTS
    base_attrs = WORLD_ATTRS.get(world, {})
    total = WORLD_TOTAL_POINTS.get(world, 15)

    result = {}
    for key in base_attrs:
        f_val = father_attrs.get(key, 0) if father_attrs else 0
        m_val = mother_attrs.get(key, 0) if mother_attrs else 0
        random_val = random.randint(0, total // len(base_attrs))
        raw = (f_val * 0.4) + (m_val * 0.4) + (random_val * 0.2)
        result[key] = max(0, min(round(raw), 5))

    current_total = sum(result.values())
    if current_total != total:
        diff = total - current_total
        keys = list(result.keys())
        for _ in range(abs(diff)):
            k = random.choice(keys)
            if diff > 0 and result[k] < 5:
                result[k] += 1
            elif diff < 0 and result[k] > 0:
                result[k] -= 1

    return result
