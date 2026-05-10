import logging
from datetime import datetime

logger = logging.getLogger(__name__)

MAX_TALENT_SLOTS = 3

BODY_TALENT_KEYWORDS = ["health", "strength", "athlete", "fitness", "strong", "body", "体", "健", "力"]
MIND_TALENT_KEYWORDS = ["intelligence", "genius", "memory", "smart", "悟", "智", "脑"]

DEFAULT_DECAY = {
    "body": {"half_age": 40, "null_age": 60},
    "mind": {"half_age": 70, "null_age": 80},
    "other": {"half_age": 999, "null_age": 999},
}


def get_talent_category(talent):
    name = talent.get("name", "")
    desc = talent.get("desc", "")
    effect = talent.get("effect", {})
    stats = effect.get("stats_mod", {})
    text = f"{name} {desc}".lower()

    body_attrs = {"health", "strength"}
    if any(k in body_attrs for k in stats.keys()):
        return "body"
    if any(kw in text for kw in BODY_TALENT_KEYWORDS):
        return "body"

    mind_attrs = {"intelligence"}
    if any(k in mind_attrs for k in stats.keys()):
        return "mind"
    if any(kw in text for kw in MIND_TALENT_KEYWORDS):
        return "mind"

    return "other"


def calculate_decay_multiplier(talent, current_age):
    category = get_talent_category(talent)
    decay = talent.get("decay_config", DEFAULT_DECAY.get(category, DEFAULT_DECAY["other"]))
    half_age = decay.get("half_age", 999)
    null_age = decay.get("null_age", 999)

    if current_age >= null_age:
        return 0.0
    if current_age >= half_age:
        return 0.5
    return 1.0


def apply_talent_decay(talents, current_age):
    result = []
    for t in talents:
        multiplier = calculate_decay_multiplier(t, current_age)
        decayed = dict(t)
        if multiplier < 1.0:
            effect = decayed.get("effect", {})
            stats_mod = dict(effect.get("stats_mod", {}))
            for k, v in stats_mod.items():
                stats_mod[k] = round(v * multiplier)
            effect["stats_mod"] = stats_mod
            decayed["effect"] = effect
            decayed["decay_multiplier"] = multiplier
            decayed["decay_active"] = True
        else:
            decayed["decay_active"] = False
        result.append(decayed)
    return result


def try_add_talent(current_talents, new_talent):
    if len(current_talents) < MAX_TALENT_SLOTS:
        current_talents.append(new_talent)
        return {"action": "added", "talents": current_talents, "replaced": None}

    slot_weights = [t.get("slot_weight", 1.0) for t in current_talents]
    new_weight = new_talent.get("slot_weight", 1.0)

    min_idx = 0
    min_weight = slot_weights[0]
    for i, w in enumerate(slot_weights):
        if w < min_weight:
            min_weight = w
            min_idx = i

    if new_weight <= min_weight:
        return {"action": "rejected", "talents": current_talents, "replaced": None, "reason": "新天赋权重不足"}

    replaced = current_talents.pop(min_idx)
    current_talents.append(new_talent)
    return {"action": "replaced", "talents": current_talents, "replaced": replaced}


def get_active_talent_effects(talents, current_age):
    decayed = apply_talent_decay(talents, current_age)
    total_stats = {}
    total_tags = set()
    for t in decayed:
        if t.get("decay_multiplier", 1.0) <= 0.0:
            continue
        effect = t.get("effect", {})
        for k, v in effect.get("stats_mod", {}).items():
            total_stats[k] = total_stats.get(k, 0) + v
        for tag in effect.get("tags_add", []):
            total_tags.add(tag)
    return total_stats, list(total_tags)
