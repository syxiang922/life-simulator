"""
运势系统

每游戏年随机生成运势分数（1-10），15%概率触发水逆。
运势决定事件概率和属性增减的提示信息，
影响事件生成的概率和结果的倾向性。
"""
import random
import logging

logger = logging.getLogger(__name__)

FORTUNE_KEY = "fortune"
MERCURY_RETRO_KEY = "mercury_retro"
BAD_LUCK_EVENTS = [
    "钱包被偷了，损失了一笔钱。",
    "踩到香蕉皮摔了一跤不轻。",
    "手机屏幕摔碎了，换屏不便宜。",
    "淋了场大雨，感冒了好几天。",
    "领导突然安排了加班，计划泡汤。",
    "投资的项目突然暴雷，血本无归。",
    "吵架得罪了邻居。",
    "电脑硬盘坏了，重要的文件全没了。",
]

CHILD_BAD_LUCK_EVENTS = [
    "你心爱的玩具摔坏了，哭了好一阵。",
    "你着凉发烧了，在家里难受了两天。",
    "你跑闹时摔了一跤，膝盖擦破了皮。",
    "你把奶瓶打翻了，衣服和被子都弄湿了。",
    "你在外面玩时和别的小朋友闹了别扭，委屈得直掉眼泪。",
]

TEEN_BAD_LUCK_EVENTS = [
    "你弄丢了文具和零花钱，心里懊恼了很久。",
    "你淋了一场大雨，感冒了好几天。",
    "你和同学闹了误会，心情低落了一整天。",
    "你赶路时摔了一跤，疼得半天缓不过来。",
]

_fortune_cache = {}


def init_year_fortune(player_id, age):
    """初始化玩家某一岁的运势数据。

    运势分1-10（随机整数），15%概率触发水逆。
    运势分数确定运势等级（大凶/小凶/平/小吉/大吉），影响属性系数。
    若该岁已存在运势，直接返回已有数据。

    Args:
        player_id: 玩家ID
        age: 当前年龄

    Returns:
        运势数据字典，包含 score、is_mercury_retro、age、modifier、label
    """
    key = f"{FORTUNE_KEY}:{player_id}:{age}"
    existing = _fortune_cache.get(key)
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

    _fortune_cache[key] = fortune_data
    return fortune_data


def get_year_fortune(player_id, age):
    """获取玩家某一岁的运势数据，若不存在则自动初始化。

    Args:
        player_id: 玩家ID
        age: 当前年龄

    Returns:
        运势数据字典
    """
    key = f"{FORTUNE_KEY}:{player_id}:{age}"
    data = _fortune_cache.get(key)
    if data is None:
        return init_year_fortune(player_id, age)
    return data


def get_mercury_retro_event(age):
    """获取一条水逆期间的厄运事件描述。

    18岁以下的玩家不会触发"投资"或"贷款"相关事件。

    Args:
        age: 当前年龄

    Returns:
        随机选取的厄运事件描述字符串
    """
    if age <= 6:
        pool = CHILD_BAD_LUCK_EVENTS
    elif age < 18:
        pool = TEEN_BAD_LUCK_EVENTS
    else:
        pool = BAD_LUCK_EVENTS

    return random.choice(pool)


def should_trigger_bad_luck(fortune_data):
    """判断是否应该触发厄运事件。

    水逆时50%概率触发厄运；运势分数<=3时30%概率触发；否则不触发。

    Args:
        fortune_data: 运势数据字典

    Returns:
        布尔值：是否触发厄运
    """
    score = fortune_data.get("score", 5)
    is_mercury = fortune_data.get("is_mercury_retro", False)

    if is_mercury:
        return random.random() < 0.5
    if score <= 3:
        return random.random() < 0.3
    return False


def get_fortune_prompt_hint(fortune_data):
    """根据运势数据生成供AI的提示信息，影响事件生成倾向。

    Args:
        fortune_data: 运势数据字典

    Returns:
        格式化的运势提示字符串，包含运势等级和事件倾向建议
    """
    is_mercury = fortune_data.get("is_mercury_retro", False)
    label = fortune_data.get("label", "平")

    hints = [f"当前运势：{label}"]

    if is_mercury:
        hints.append("注意！水逆期间！容易产生差错。增加负面标签事件，负面事件概率增加50%")
    elif label in ("大凶", "小凶"):
        hints.append("运势不太平，容易遇到负面事件")
    elif label in ("大吉", "小吉"):
        hints.append("运势不错，容易遇到一些正面事件")

    return "\n".join(hints)
