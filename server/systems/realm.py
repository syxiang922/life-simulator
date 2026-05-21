"""
修仙境界系统

定义修仙世界的境界体系、寿命、突破规则等。

13个大境界，每个分 初/中/后/巅峰 4个阶段 = 52个阶段
每个大境界有对应的寿命上限、突破难度、事件间隔等

核心规则：
- 突破渡劫可能失败（走火入魔/重伤）
- 非突破年间隔较长（闭关修炼为主）
- 日常事件（收徒、门派争斗、寻觅法宝、双修等）穿插其间
"""

import random
import logging

logger = logging.getLogger(__name__)

# ========== 境界定义 ==========
# 每个"大境界"包含：名称、子阶段、寿命上限、突破难度(0-1越高越难)、事件间隔(年)
REALM_DEFINITIONS = [
    {
        "name": "炼气",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 200,
        "breakthrough_difficulty": 0.1,
        "event_interval": 5,
        "desc": "吐纳天地灵气，凝练气感",
    },
    {
        "name": "筑基",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 500,
        "breakthrough_difficulty": 0.2,
        "event_interval": 10,
        "desc": "气海成型，道基初立",
    },
    {
        "name": "结丹",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 800,
        "breakthrough_difficulty": 0.35,
        "event_interval": 15,
        "desc": "真元凝聚金丹，修为大增",
    },
    {
        "name": "元婴",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 1500,
        "breakthrough_difficulty": 0.5,
        "event_interval": 20,
        "desc": "元神化婴，神通初显",
    },
    {
        "name": "化神",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 3000,
        "breakthrough_difficulty": 0.6,
        "event_interval": 30,
        "desc": "元神通天，感天地法则",
    },
    {
        "name": "炼虚",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 5000,
        "breakthrough_difficulty": 0.7,
        "event_interval": 40,
        "desc": "炼化虚空，掌握空间之力",
    },
    {
        "name": "合体",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 8000,
        "breakthrough_difficulty": 0.75,
        "event_interval": 50,
        "desc": "天人合一，道法自然",
    },
    {
        "name": "大乘",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 15000,
        "breakthrough_difficulty": 0.85,
        "event_interval": 60,
        "desc": "大道将成，渡劫在即",
    },
    {
        "name": "真仙",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 99999,
        "breakthrough_difficulty": 0.9,
        "event_interval": 100,
        "desc": "飞升仙界，长生不老",
    },
    {
        "name": "金仙",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 99999,
        "breakthrough_difficulty": 0.93,
        "event_interval": 200,
        "desc": "金仙不朽，遨游三界",
    },
    {
        "name": "太乙",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 99999,
        "breakthrough_difficulty": 0.96,
        "event_interval": 300,
        "desc": "太乙道果，执掌一方天规",
    },
    {
        "name": "大罗",
        "stages": ["初期", "中期", "后期", "巅峰"],
        "lifespan": 99999,
        "breakthrough_difficulty": 0.98,
        "event_interval": 500,
        "desc": "大罗金仙，超脱轮回",
    },
    {
        "name": "道祖",
        "stages": ["圆满"],
        "lifespan": 99999,
        "breakthrough_difficulty": 1.0,
        "event_interval": 1000,
        "desc": "道祖鸿蒙，万法之源",
    },
]

# 展平为有序列表，方便索引
ALL_STAGES = []
_realm_idx = 0
for realm in REALM_DEFINITIONS:
    for stage in realm["stages"]:
        ALL_STAGES.append({
            "realm_index": _realm_idx,
            "realm_name": realm["name"],
            "stage_name": stage,
            "full_name": f"{realm['name']}{stage}",
            "lifespan": realm["lifespan"],
            "breakthrough_difficulty": realm["breakthrough_difficulty"],
            "event_interval": realm["event_interval"],
            "desc": realm["desc"],
            "is_peak": stage == realm["stages"][-1],
        })
    _realm_idx += 1

# 大境界名列表（用于前端显示）
REALM_NAMES = [r["name"] for r in REALM_DEFINITIONS]

# 突破相关的提示词片段
BREAKTHROUGH_PROMPTS = {
    "炼气": "灵气在体内运转越来越流畅，气海将成，突破在即",
    "筑基": "气海涌动，道基将立，需凝神静气",
    "结丹": "真元翻涌，金丹将凝，成败在此一举",
    "元婴": "元神震荡，化婴之劫将至，需万分小心",
    "化神": "元神与天地共鸣，突破之兆已现",
    "炼虚": "虚空之力涌来，需稳住心神",
    "合体": "天地人三才将合为一，道法自然",
    "大乘": "大道将成，天劫将至，九重雷劫",
    "真仙": "飞升仙劫，仙凡之隔",
    "金仙": "金仙之劫，心魔来袭",
    "太乙": "太乙道果，天罚降临",
    "大罗": "大罗之劫，轮回破碎",
    "道祖": "道祖鸿蒙，万法归一",
}

# 走火入魔/突破失败后果
BREAKTHROUGH_FAILURE_EFFECTS = [
    {"health": -3, "intelligence": -1, "desc": "走火入魔，经脉受损，修为倒退"},
    {"health": -2, "strength": -2, "desc": "突破失败，真元逆流，战力大损"},
    {"health": -2, "luck": -2, "desc": "心魔入侵，道心蒙尘，气运骤降"},
    {"health": -4, "desc": "雷劫反噬，肉身重创"},
]

# 突破成功效果
BREAKTHROUGH_SUCCESS_EFFECTS = [
    {"health": 2, "intelligence": 1, "desc": "突破成功！修为大增，神清气爽"},
    {"health": 1, "strength": 2, "desc": "突破成功！战力飙升，气势如虹"},
    {"health": 1, "intelligence": 1, "luck": 1, "desc": "突破成功！悟性大增，机缘将至"},
]


def get_stage_by_index(index: int) -> dict:
    if 0 <= index < len(ALL_STAGES):
        return ALL_STAGES[index]
    return ALL_STAGES[-1]


def get_stage_full_name(index: int) -> str:
    stage = get_stage_by_index(index)
    return stage["full_name"]


def get_lifespan(stage_index: int) -> int:
    stage = get_stage_by_index(stage_index)
    return stage["lifespan"]


def get_event_interval(stage_index: int) -> int:
    stage = get_stage_by_index(stage_index) if stage_index < len(ALL_STAGES) else ALL_STAGES[-1]
    return stage["event_interval"]


def is_peak_stage(stage_index: int) -> bool:
    if stage_index >= len(ALL_STAGES):
        return True
    return ALL_STAGES[stage_index]["is_peak"]


def is_max_stage(stage_index: int) -> bool:
    return stage_index >= len(ALL_STAGES) - 1


def should_breakthrough(stage_index: int, age: int) -> bool:
    if is_max_stage(stage_index):
        return False
    if not is_peak_stage(stage_index):
        return False
    return True


def attempt_breakthrough(stage_index: int, attrs: dict, talents: list) -> dict:
    if is_max_stage(stage_index):
        return {"success": False, "reason": "已达最高境界"}

    current = get_stage_by_index(stage_index)
    next_stage = get_stage_by_index(stage_index + 1)
    difficulty = next_stage["breakthrough_difficulty"]

    luck = attrs.get("luck", 3)
    intelligence = attrs.get("intelligence", 3)
    health = attrs.get("health", 3)

    base_chance = 1.0 - difficulty

    talent_bonus = 0.0
    for t in talents:
        effect = t.get("effect", {})
        stats_mod = effect.get("stats_mod", {})
        if "luck" in stats_mod:
            talent_bonus += stats_mod["luck"] * 0.03
        if "intelligence" in stats_mod:
            talent_bonus += stats_mod["intelligence"] * 0.02

    attr_bonus = (luck * 0.05) + (intelligence * 0.03) + (health * 0.02)
    final_chance = min(0.95, base_chance + attr_bonus + talent_bonus)

    roll = random.random()

    if roll < final_chance:
        effect = random.choice(BREAKTHROUGH_SUCCESS_EFFECTS)
        new_stage_index = stage_index + 1
        return {
            "success": True,
            "new_stage": new_stage_index,
            "new_stage_name": get_stage_full_name(new_stage_index),
            "effect": effect,
            "chance": round(final_chance, 2),
        }
    else:
        effect = random.choice(BREAKTHROUGH_FAILURE_EFFECTS)
        return {
            "success": False,
            "new_stage": stage_index,
            "new_stage_name": get_stage_full_name(stage_index),
            "effect": effect,
            "chance": round(final_chance, 2),
        }


def advance_sub_stage(stage_index: int) -> int:
    if is_max_stage(stage_index):
        return stage_index
    current = get_stage_by_index(stage_index)
    next_stage = get_stage_by_index(stage_index + 1)
    if current["realm_index"] == next_stage["realm_index"]:
        return stage_index + 1
    return stage_index


def get_death_age(stage_index: int) -> int:
    lifespan = get_lifespan(stage_index)
    variation = int(lifespan * 0.1)
    return lifespan + random.randint(-variation, variation)


def calculate_next_event_age(current_age: int, stage_index: int) -> int:
    interval = get_event_interval(stage_index)
    variation = max(1, interval // 5)
    return current_age + interval + random.randint(-variation, variation)


def get_meditation_text(age: int, stage_index: int) -> str:
    stage = get_stage_by_index(stage_index)
    texts = [
        f"闭关修炼，{stage['realm_name']}境界稳固提升中…",
        f"潜心修炼，体内灵力缓缓运转…",
        f"打坐参悟，道心稳固…",
        f"闭关数载，修为精进…",
        f"静心修炼，{stage['realm_name']}之力日益浑厚…",
        f"吐纳灵气，感悟天地…",
        f"参悟大道，心无旁骛…",
        f"闭关苦修，道行日深…",
    ]
    return random.choice(texts)


def get_realm_info(stage_index: int) -> dict:
    if stage_index >= len(ALL_STAGES):
        stage_index = len(ALL_STAGES) - 1
    stage = get_stage_by_index(stage_index)
    return {
        "stage_index": stage_index,
        "full_name": stage["full_name"],
        "realm_name": stage["realm_name"],
        "stage_name": stage["stage_name"],
        "lifespan": stage["lifespan"],
        "event_interval": stage["event_interval"],
        "is_peak": stage["is_peak"],
        "desc": stage["desc"],
    }
