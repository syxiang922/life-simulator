"""
遗产系统

管理跨游戏的遗产传承与因果系统：
- 遗产数据（前代角色财产）的存取
- 业力（karma）的累积与影响
- 遗产继承时天赋的传递
- 子女天赋的计算（基于父母天赋的遗传）
"""
import json
import random
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

LEGACY_KEY = "legacy"
KARMA_KEY = "karma"
FAMILY_KEY = "family"

_legacy_cache = {}
_karma_cache = {}


def save_legacy(player_id, report):
    """保存玩家的遗产数据（前代角色财产）。

    从游戏结束报告中提取关键信息，存入缓存。

    Args:
        player_id: 玩家ID
        report: 游戏结束报告字典，包含 age、attrs、ending_title_name、death_cause、karma、talents、nickname、score 等

    Returns:
        保存的遗产数据字典
    """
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

    _legacy_cache[player_id] = legacy_data
    return legacy_data


def get_legacy(player_id):
    """获取玩家的遗产数据。

    Args:
        player_id: 玩家ID

    Returns:
        遗产数据字典，若不存在则返回 None
    """
    return _legacy_cache.get(player_id)


def get_karma(player_id):
    """获取玩家的业力值。

    Args:
        player_id: 玩家ID

    Returns:
        业力值（整数），若无记录则返回0
    """
    data = _karma_cache.get(player_id)
    if data is not None:
        if isinstance(data, (int, float)):
            return data
        return data.get("value", 0)
    return 0


def update_karma(player_id, delta):
    """更新玩家的业力值，在当前值基础上增加变化量。

    Args:
        player_id: 玩家ID
        delta: 业力变化量（正值增加，负值减少）

    Returns:
        更新后的业力值
    """
    current = get_karma(player_id)
    new_val = current + delta
    _karma_cache[player_id] = {
        "value": new_val,
        "updated": datetime.now().isoformat(),
    }
    return new_val


def apply_karma_to_new_game(player_id):
    """根据玩家的累积业力值，在新游戏中获得的加成或惩罚。

    业力>100时获SSR天赋概率提升；业力<-100时获属性惩罚。

    Args:
        player_id: 玩家ID

    Returns:
        字典，包含 karma、ssr_boost、attr_penalty 等对应的变更
    """
    karma = get_karma(player_id)

    result = {"karma": karma, "ssr_boost": False, "attr_penalty": False}

    if karma > 100:
        result["ssr_boost"] = True
        result["ssr_multiplier"] = 2.0
        return result

    if karma < -100:
        result["attr_penalty"] = True
        result["attr_multiplier"] = 0.5

    return result


def consume_legacy(player_id):
    """消耗（取出并删除）玩家的遗产数据，用于创建新的游戏。

    Args:
        player_id: 玩家ID

    Returns:
        遗产数据字典，若不存在则返回 None
    """
    legacy = get_legacy(player_id)
    if not legacy:
        return None

    _legacy_cache.pop(player_id, None)
    return legacy


def get_inheritance_bonus(legacy_data):
    """根据上一代的遗产数据计算传家加成。

    继承上一代10%资产（上限50000），50%概率继承一个天赋，及业力值。

    Args:
        legacy_data: 上一代的遗产数据字典

    Returns:
        传家加成字典，包含 money、talents、karma、parent_attrs
    """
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
