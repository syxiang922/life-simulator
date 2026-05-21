"""
天赋槽位系统
管理玩家天赋的槽位分配、衰退机制和效果计算，包括：
- 天赋分类（身体/精神/其他）及对应的衰退配置
- 天赋衰退系数的计算与衰减效果的应用
- 天赋槽位的添加与替换（基于权重比较）
- 激活天赋的属性效果汇总
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# 最大天赋槽位数量
MAX_TALENT_SLOTS = 5

# 身体类天赋的关键词标识
BODY_TALENT_KEYWORDS = ["health", "strength", "athlete", "fitness", "strong", "body", "体", "健", "力"]
# 精神类天赋的关键词标识
MIND_TALENT_KEYWORDS = ["intelligence", "genius", "memory", "smart", "悟", "智", "脑"]

# 各类别天赋的默认衰退配置：half_age 为半衰年龄，null_age 为完全失效年龄
DEFAULT_DECAY = {
    "body": {"half_age": 40, "null_age": 60},
    "mind": {"half_age": 70, "null_age": 80},
    "other": {"half_age": 999, "null_age": 999},
}


def get_talent_category(talent):
    """判断天赋所属的类别（body/mind/other）。

    先检查天赋效果中的属性修改是否包含身体/精神属性，
    再检查天赋名称和描述中是否包含类别关键词。

    参数:
        talent: 天赋数据字典，包含 name、desc、effect 等字段

    返回:
        类别字符串："body"、"mind" 或 "other"
    """
    name = talent.get("name", "")
    desc = talent.get("desc", "")
    effect = talent.get("effect", {})
    stats = effect.get("stats_mod", {})
    text = f"{name} {desc}".lower()

    # 检查效果属性中是否包含身体类属性
    body_attrs = {"health", "strength"}
    if any(k in body_attrs for k in stats.keys()):
        return "body"
    if any(kw in text for kw in BODY_TALENT_KEYWORDS):
        return "body"

    # 检查效果属性中是否包含精神类属性
    mind_attrs = {"intelligence"}
    if any(k in mind_attrs for k in stats.keys()):
        return "mind"
    if any(kw in text for kw in MIND_TALENT_KEYWORDS):
        return "mind"

    return "other"


def calculate_decay_multiplier(talent, current_age):
    """计算天赋在当前年龄的衰退系数。

    超过失效年龄时系数为0（完全失效），超过半衰年龄时系数为0.5（半衰），
    否则系数为1.0（完全有效）。

    参数:
        talent: 天赋数据字典
        current_age: 当前年龄

    返回:
        衰退系数（0.0、0.5 或 1.0）
    """
    category = get_talent_category(talent)
    # 优先使用天赋自定义的衰退配置，否则使用类别默认配置
    decay = talent.get("decay_config", DEFAULT_DECAY.get(category, DEFAULT_DECAY["other"]))
    half_age = decay.get("half_age", 999)
    null_age = decay.get("null_age", 999)

    if current_age >= null_age:
        return 0.0
    if current_age >= half_age:
        return 0.5
    return 1.0


def apply_talent_decay(talents, current_age):
    """对天赋列表中的每个天赋应用衰退效果。

    根据当前年龄计算衰退系数，将属性修改值乘以衰退系数。

    参数:
        talents: 天赋列表
        current_age: 当前年龄

    返回:
        应用了衰退效果后的天赋列表副本
    """
    result = []
    for t in talents:
        multiplier = calculate_decay_multiplier(t, current_age)
        decayed = dict(t)
        if multiplier < 1.0:
            # 衰退生效：将属性修改值乘以衰退系数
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
    """尝试将新天赋添加到天赋槽位中。

    若槽位未满则直接添加；若已满则比较新天赋与最弱天赋的权重，
    新天赋权重更高时替换最弱天赋，否则拒绝添加。

    参数:
        current_talents: 当前的天赋列表（会被原地修改）
        new_talent: 要添加的新天赋字典

    返回:
        结果字典，包含：
        - action: "added"（直接添加）、"replaced"（替换）或 "rejected"（拒绝）
        - talents: 更新后的天赋列表
        - replaced: 被替换的天赋（仅 action="replaced" 时有值）
        - reason: 拒绝原因（仅 action="rejected" 时有值）
    """
    # 槽位未满，直接添加
    if len(current_talents) < MAX_TALENT_SLOTS:
        current_talents.append(new_talent)
        return {"action": "added", "talents": current_talents, "replaced": None}

    # 槽位已满，比较权重决定是否替换
    slot_weights = [t.get("slot_weight", 1.0) for t in current_talents]
    new_weight = new_talent.get("slot_weight", 1.0)

    # 找到权重最低的槽位
    min_idx = 0
    min_weight = slot_weights[0]
    for i, w in enumerate(slot_weights):
        if w < min_weight:
            min_weight = w
            min_idx = i

    # 新天赋权重不足以替换任何现有天赋
    if new_weight <= min_weight:
        return {"action": "rejected", "talents": current_talents, "replaced": None, "reason": "新天赋权重不足"}

    # 替换权重最低的天赋
    replaced = current_talents.pop(min_idx)
    current_talents.append(new_talent)
    return {"action": "replaced", "talents": current_talents, "replaced": replaced}


def get_active_talent_effects(talents, current_age):
    """汇总所有激活天赋的属性效果和标签。

    先应用衰退，再跳过完全失效的天赋，汇总剩余天赋的属性修改和标签。

    参数:
        talents: 天赋列表
        current_age: 当前年龄

    返回:
        (total_stats, total_tags) 元组：
        - total_stats: 属性修改汇总字典 {属性名: 总修改值}
        - total_tags: 标签列表（去重后）
    """
    decayed = apply_talent_decay(talents, current_age)
    total_stats = {}
    total_tags = set()
    for t in decayed:
        # 跳过完全失效的天赋
        if t.get("decay_multiplier", 1.0) <= 0.0:
            continue
        effect = t.get("effect", {})
        # 累加属性修改值
        for k, v in effect.get("stats_mod", {}).items():
            total_stats[k] = total_stats.get(k, 0) + v
        # 收集标签（去重）
        for tag in effect.get("tags_add", []):
            total_tags.add(tag)
    return total_stats, list(total_tags)
