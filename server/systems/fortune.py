import random
import logging
from datetime import datetime
from redis_client import r_set, r_get, r_hset, r_hget

logger = logging.getLogger(__name__)

FORTUNE_KEY = "fortune"
MERCURY_RETRO_KEY = "mercury_retro"

BAD_LUCK_TAGS = ["挫折", "倒霉", "破财", "生病", "意外", "失败", "损失", "被骗"]
BAD_LUCK_EVENTS = [
    "钱包被偷了，损失了一笔钱。",
    "出门踩到了一坨不明物体。",
    "手机屏幕摔碎了，修理费不菲。",
    "感冒发烧，不得不请假休息。",
    "被领导当众批评，颜面尽失。",
    "投资的项目突然暴雷，血本无归。",
    "相亲对象放了你鸽子。",
    "电脑硬盘坏了，重要文件全丢了。",
]


def init_year_fortune(player_id, age):
    key = f"{FORTUNE_KEY}:{player_id}:{age}"
    existing = r_get(key)
    if existing is not None:
        return existing

    fortune_score = random.randint(1, 10)
    is_mercury_retro = random.random() < 0.15

    fortune_data = {
        "score": fortune_score,
        "is_mercury_retro": is_mercury_retro,
        "age": age,
        "modifier": 1.0,
    }

    if fortune_score <= 3:
        fortune_data["label"] = "大凶"
        fortune_data["modifier"] = 0.7
    elif fortune_score <= 5:
        fortune_data["label"] = "小凶"
        fortune_data["modifier"] = 0.85
    elif fortune_score <= 7:
        fortune_data["label"] = "平"
        fortune_data["modifier"] = 1.0
    elif fortune_score <= 9:
        fortune_data["label"] = "小吉"
        fortune_data["modifier"] = 1.15
    else:
        fortune_data["label"] = "大吉"
        fortune_data["modifier"] = 1.3

    if is_mercury_retro:
        fortune_data["label"] = "水逆"
        fortune_data["modifier"] *= 0.6

    r_set(key, fortune_data, ex=7200)
    return fortune_data


def get_year_fortune(player_id, age):
    key = f"{FORTUNE_KEY}:{player_id}:{age}"
    data = r_get(key)
    if data is None:
        return init_year_fortune(player_id, age)
    return data


def apply_fortune_modifier(fortune_data, event_probability):
    modifier = fortune_data.get("modifier", 1.0)
    is_mercury = fortune_data.get("is_mercury_retro", False)

    adjusted = event_probability * modifier

    if is_mercury:
        adjusted *= 1.5

    return min(adjusted, 1.0)


def get_mercury_retro_event(age):
    if age < 18:
        pool = [e for e in BAD_LUCK_EVENTS if "相亲" not in e and "投资" not in e]
    else:
        pool = BAD_LUCK_EVENTS

    return random.choice(pool)


def should_trigger_bad_luck(fortune_data):
    score = fortune_data.get("score", 5)
    is_mercury = fortune_data.get("is_mercury_retro", False)

    if is_mercury:
        return random.random() < 0.5
    if score <= 3:
        return random.random() < 0.3
    return False


def get_fortune_prompt_hint(fortune_data):
    is_mercury = fortune_data.get("is_mercury_retro", False)
    label = fortune_data.get("label", "平")

    hints = [f"今年运势：{label}"]

    if is_mercury:
        hints.append("今年是水逆年！必须生成带有挫折、倒霉标签的事件，负面事件概率提升50%")
    elif label in ("大凶", "小凶"):
        hints.append("今年运势较差，适当增加挫折事件")
    elif label in ("大吉", "小吉"):
        hints.append("今年运势不错，可以生成一些好运事件")

    return "\n".join(hints)
