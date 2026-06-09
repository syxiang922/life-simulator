"""
游戏核心服务模块

本模块是人生模拟器游戏的核心业务逻辑层，负责：
- 天赋（talent）系统的抽取、刷新与加成计算
- AI 事件生成的调用与结果解析
- 游戏年份事件匹配与副作用处理
- 世界观（现代都市/修仙/八字）相关的配置与提示生成
- 运势、时代背景、社交评论等辅助系统的集成
"""
import random
import json
import asyncio
import httpx
import re
import logging
from config import settings
from log_service import send_log
from database import SessionLocal
from models.event import Talent
from event_matcher import GameContext, match_events
from ai_prompts import (
    SYSTEM_PROMPT, STORY_PROMPT_TEMPLATE, ENCOUNTER_PROMPT_TEMPLATE,
    JSON_TEMPLATE,
)
from validators import validate_ai_response
from systems.talent_slots import try_add_talent, apply_talent_decay
from systems.world_system import (
    get_world_year, generate_era_prompt_context,
)
from systems.fortune import init_year_fortune, get_year_fortune, should_trigger_bad_luck, get_fortune_prompt_hint
from systems.social import generate_comments, save_comments
from systems.analytics import save_diary_entry
from systems.relationship import update_relation
from systems.legacy import update_karma
from validators import record_circuit_failure, reset_circuit_breaker, is_circuit_open, get_safe_event

logger = logging.getLogger(__name__)

# 世界观名称映射
WORLD_NAMES = {"modern": "现代都市", "xianxia": "凡人修仙", "bazi": "八字世界"}

# 各世界观的初始属性模板（均为0，玩家分配点数后覆盖）
WORLD_ATTRS = {
    "modern": {"health": 0, "wealth": 0, "intelligence": 0, "appearance": 0, "social": 0},
    "xianxia": {"health": 0, "strength": 0, "intelligence": 0, "luck": 0},
}

# 各世界观可分配的总属性点数
WORLD_TOTAL_POINTS = {"modern": 15, "xianxia": 12}

# 游戏中途可抽取天赋的年龄节点
MID_GAME_DRAW_AGES = [18, 28, 38, 48, 58, 68, 78, 88, 98]

# 主线剧情切换的年龄节点
MAINLINE_SWITCH_AGES = [18, 25, 35, 50, 65]

# 天赋品质对应的初始金钱基础金额
TALENT_MONEY_BASE = {
    "SS": 2000000, "S": 1000000, "A": 500000,
    "epic": 1000000, "rare": 200000, "common": 10000,
    "B": 200000, "C": 50000, "D": 10000,
}
TALENT_MONEY_BASE_NEGATIVE = {
    "SS": 1000000, "S": 500000, "A": 250000,
    "epic": 500000, "rare": 100000, "common": 5000,
    "B": 100000, "C": 25000, "D": 5000,
}

# 默认选项（非关键事件和平淡事件使用）
DEFAULT_CHOICES = [
    {"id": "a", "text": "大胆尝试", "type": "risky"},
    {"id": "b", "text": "谨慎应对", "type": "conservative"},
    {"id": "c", "text": "稳妥处理", "type": "normal"},
]


def calculate_init_money(talents, default_attrs, world):
    """根据天赋品质和财富属性计算初始金钱"""
    if world == "xianxia":
        return 0
    for t in (talents or []):
        is_negative = t.get("negative", False)
        base_map = TALENT_MONEY_BASE_NEGATIVE if is_negative else TALENT_MONEY_BASE
        grade = t.get("grade", t.get("rarity", "C"))
        base_money = base_map.get(grade, 10000)
        wealth_points = default_attrs.get("wealth", 1)
        return base_money * max(wealth_points, 1)
    return 0

# 现代世界观的主线方向定义，包含名称、图标、描述和匹配标签
DEFAULT_MAINLINES = {
    "modern": [
        {"name": "学业", "icon": "📚", "desc": "专注学习、考试、升学、留学", "tags": ["学业", "考试", "升学", "校园"]},
        {"name": "工作", "icon": "💼", "desc": "职业发展、升职、跳槽、职场", "tags": ["工作", "职场", "升职", "跳槽"]},
        {"name": "恋爱", "icon": "💕", "desc": "恋爱、约会、婚姻、情感", "tags": ["恋爱", "约会", "婚姻", "情感"]},
        {"name": "家庭", "icon": "👨‍👩‍👧", "desc": "亲情、育儿、养老、家族", "tags": ["家庭", "亲情", "育儿", "养老"]},
        {"name": "创业", "icon": "🚀", "desc": "商业、投资、财富积累", "tags": ["创业", "商业", "投资", "财富"]},
        {"name": "艺术", "icon": "🎨", "desc": "音乐、绘画、写作等艺术追求", "tags": ["艺术", "音乐", "绘画", "写作"]},
        {"name": "冒险", "icon": "🌍", "desc": "旅行、极限运动、探索", "tags": ["冒险", "旅行", "运动", "探索"]},
    ]
}

# AI 生成事件时使用的年龄阶段与属性变化约束提示词
AGE_CONSTRAINTS = """【年龄阶段约束】
- **0-6岁（幼儿期）**：被动事件为主，家庭教育、启蒙、天真童年。禁止投资/创业/恋爱。
- **0-6岁补充**：禁止出现“你的钱包”“你的手机”“你加班”“你投资亏钱”这类成人语境；若涉及金钱，只能写成家庭为你花费、家里损失、玩具或物品损坏。
- **7-12岁（童年期）**：学校生活、友谊、探索兴趣。禁止投资/创业/恋爱。
- **13-17岁（青春期）**：学业压力、青春烦恼、升学选择、校园生活、叛逆行为。
- **18-25岁（青年期）**：高考、大学、初恋、职业选择、独立生活、参军等。
- **26-35岁（成年期）**：事业发展、恋爱结婚、生子育儿。
- **36-50岁（中年期）**：事业巅峰、家庭责任、财富积累、中年危机。
- **51-65岁（中老年期）**：职业稳定、子女教育、健康关注、退休规划。
- **66-80岁（老年期）**：退休生活、健康问题、家族传承。

【属性变化规则】
- 每次根据事件内容决定变化的属性，不必全部属性都变。
- 【关键】文中若涉及金钱数额，attrChange.money必须与文中金额完全一致！
- 金钱变化幅度50-5000。
- 冒险/违法选项：money大幅波动，health或social必须有负面惩罚。
- 保守/学习选项：属性稳定小幅增长（+1或+2）。
- 【关键】每个事件必须是有冲突的情境！禁止"今天和往常一样"这种平淡事件。"""

# 已使用过的事件ID集合，用于避免同一局游戏中重复出现相同事件
used_events: set = set()


def _talents_from_db(world, age_group=None, polarity=None):
    db = SessionLocal()
    try:
        q = db.query(Talent).filter(Talent.is_active == 1, Talent.world == world)
        if age_group:
            q = q.filter(Talent.age_group == age_group)
        if polarity:
            q = q.filter(Talent.polarity == polarity)
        rows = q.all()
        return [_talent_row_to_dict(r) for r in rows]
    finally:
        db.close()


def _talent_row_to_dict(row):
    return {
        "id": row.talent_id,
        "name": row.name,
        "grade": row.grade,
        "desc": row.description,
        "effect": row.effect or {},
        "rarity": row.rarity or 0.1,
        "negative": row.polarity == "negative",
        "decay_config": getattr(row, "decay_config", None),
        "slot_weight": getattr(row, "slot_weight", 1.0),
        "is_premium": getattr(row, "is_premium", False),
    }


def draw_talents(world: str, age: int = 0, exclude_names=None):
    age_group = _get_age_group(age)
    is_negative = random.random() < 0.5
    polarity = "negative" if is_negative else "positive"
    candidates = _talents_from_db(world, age_group=age_group, polarity=polarity)

    if exclude_names:
        candidates = [c for c in candidates if c.get("name") not in exclude_names]

    if not candidates:
        return {"rarity": "C", "cards": [], "negative": is_negative}

    total_weight = sum(t.get("rarity", 0.1) for t in candidates)
    selected = []
    used_names = set()
    for _ in range(3):
        r_val = random.random() * total_weight
        cumulative = 0
        picked = None
        for t in candidates:
            if t.get("name") in used_names:
                continue
            cumulative += t.get("rarity", 0.1)
            if r_val <= cumulative:
                picked = t
                break
        if not picked:
            remaining = [c for c in candidates if c.get("name") not in used_names]
            picked = random.choice(remaining) if remaining else random.choice(candidates)
        selected.append(picked)
        used_names.add(picked.get("name"))
    cards = selected[:3]

    for c in cards:
        c.setdefault("grade", "C")
        c.setdefault("negative", is_negative)
        c.setdefault("revealed", False)
        c.setdefault("refreshed", False)

    return {
        "rarity": cards[0].get("grade", "C") if cards else "C",
        "cards": cards,
        "negative": is_negative,
    }


def refresh_single(world: str, grade: str, exclude_names: list, is_negative: bool):
    polarity = "negative" if is_negative else "positive"
    all_talents = _talents_from_db(world, polarity=polarity)

    candidates = []
    for t in all_talents:
        if t.get("grade") == grade and t.get("name") not in exclude_names:
            candidates.append(t)
    if not candidates:
        for t in all_talents:
            if t.get("name") not in exclude_names:
                candidates.append(t)
    if not candidates:
        return None
    t = random.choice(candidates)
    card = {
        "id": t["id"], "name": t["name"], "grade": t.get("grade", "C"),
        "desc": t["desc"], "effect": t.get("effect", {}),
        "rarity": t.get("rarity", 0.1), "negative": is_negative,
    }
    return card


def _get_age_group(age):
    """将年龄映射到年龄分段

    Args:
        age: 实际年龄

    Returns:
        str: 年龄分段字符串，如 "0-6", "6-10", "10-18" 等
    """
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


def apply_talent_bonus(talents, attr_change):
    """计算天赋对属性变化的加成效果

    当天赋的 stats_mod 与属性变化方向一致时（正向增益正向/负向增益负向），
    额外追加 ±1 的加成。

    Args:
        talents: 天赋列表
        attr_change: 本次属性变化字典

    Returns:
        dict: 额外的属性加成字典
    """
    bonus = {}
    if not talents or not attr_change:
        return bonus
    for talent in talents:
        effect = talent.get("effect", {})
        stats_mod = effect.get("stats_mod", {})
        for attr, val in stats_mod.items():
            # 正向天赋增益正向属性变化
            if val > 0 and attr_change.get(attr, 0) > 0:
                bonus[attr] = bonus.get(attr, 0) + 1
            # 负向天赋加重负向属性变化
            elif val < 0 and attr_change.get(attr, 0) < 0:
                bonus[attr] = bonus.get(attr, 0) - 1
    return bonus


def ensure_min_choices(event):
    """确保事件至少有2个选项，不足时用默认选项补齐

    当 AI 生成的事件选项少于2个时，自动补充默认选项，
    最多补齐到3个。

    Args:
        event: 事件字典，需包含 "choices" 列表

    Returns:
        dict: 补齐选项后的事件字典
    """
    if not event:
        return event
    choices = event.get("choices")
    if not choices:
        event["choices"] = []
        choices = event["choices"]
    if len(event["choices"]) >= 2:
        return event
    # 默认选项池
    defaults = [
        {"id": "a", "text": "大胆尝试", "type": "risky"},
        {"id": "b", "text": "谨慎应对", "type": "conservative"},
        {"id": "c", "text": "稳妥处理", "type": "normal"},
    ]
    existing = {c["id"] for c in event["choices"]}
    for d in defaults:
        if len(event["choices"]) >= 3:
            break
        if d["id"] not in existing:
            event["choices"].append(d)
    return event


def get_next_age(current_age):
    """计算下一个年龄

    Args:
        current_age: 当前年龄

    Returns:
        int: 下一年龄（当前年龄+1）
    """
    return current_age + 1


def is_key_event(current_age, next_age):
    """判断是否为关键事件年份

    以30%的概率随机判定当前年份是否为关键事件。

    Args:
        current_age: 当前年龄
        next_age: 下一年龄

    Returns:
        bool: 是否为关键事件
    """
    return random.random() < 0.30


def get_should_draw(mid_game_draws, prev_age, next_age):
    """判断游戏中途是否应触发天赋抽取

    检查 prev_age 到 next_age 之间是否跨越了 MID_GAME_DRAW_AGES 中的
    天赋抽取年龄节点，且该节点尚未抽取过。

    Args:
        mid_game_draws: 已抽取过的年龄记录（dict 或 JSON 字符串）
        prev_age: 上一次的年龄
        next_age: 当前推进到的年龄

    Returns:
        int | None: 应触发抽取的年龄，无需抽取时返回 None
    """
    if isinstance(mid_game_draws, str):
        mid_game_draws = json.loads(mid_game_draws)
    if not mid_game_draws:
        mid_game_draws = {}
    # 遍历所有天赋抽取年龄节点，找到第一个跨过且未抽取的
    for draw_age in MID_GAME_DRAW_AGES:
        if draw_age > prev_age and draw_age <= next_age and not mid_game_draws.get(str(draw_age)):
            return draw_age
    return None


def get_world_hint(world):
    """获取世界观的提示文本，用于 AI 事件生成时的上下文引导

    Args:
        world: 世界观标识

    Returns:
        str: 世界观对应的提示文本
    """
    if world == "xianxia":
        return "修仙世界：事件围绕修炼/境界/门派/灵宝/仙缘。属性含义：health=体质、strength=战力、intelligence=悟性、luck=气运。"
    if world == "bazi":
        return "八字世界：事件结合八字命理/运势起伏，融入传统命理元素。"
    return "现代都市世界：事件贴近现实生活。"


def build_fortune_and_era_hints(game_id, age, world):
    """构建运势和时代背景的提示信息

    Args:
        game_id: 游戏ID
        age: 当前年龄
        world: 世界观标识

    Returns:
        tuple: (fortune_hint, era_hint, fortune_data, bad_luck_event)
    """
    fortune_data = init_year_fortune(game_id, age)
    fortune_hint = get_fortune_prompt_hint(fortune_data)
    bad_luck_event = None
    if should_trigger_bad_luck(fortune_data):
        from systems.fortune import get_mercury_retro_event
        bad_luck_event = get_mercury_retro_event(age)
    world_year = get_world_year()
    era_hint = generate_era_prompt_context(world_year)
    return fortune_hint, era_hint, fortune_data, bad_luck_event


def generate_year_events(talents, world, age, life_state, num=2, db=None):
    """生成某一年份的基础事件列表

    仅根据年龄计算生活费用支出，不再自动匹配choice事件。
    幼儿和老年阶段花费较低，成年阶段花费较高。

    Args:
        talents: 当前天赋列表
        world: 世界观标识
        age: 当前年龄
        life_state: 当前生活状态字典
        num: 期望生成的事件数量（默认2）
        db: 数据库连接（可选）

    Returns:
        list[dict]: 事件列表，每个事件包含 text 和 attr 字段
    """
    events = []

    if age > 0:
        cost = 1000
        if age <= 6:
            cost = 500
            events.append({"text": f"家里为照顾你的成长花费了{cost}元。", "attr": {"money": -cost}})
            return events
        elif age <= 18:
            cost = 800
            events.append({"text": f"家里在你这一年的学习和生活上支出了{cost}元。", "attr": {"money": -cost}})
            return events
        elif age <= 22:
            cost = 1200
        elif age <= 60:
            cost = 1500
        else:
            cost = 1000
        events.append({"text": f"你的成长过程中花费了生活费{cost}元。", "attr": {"money": -cost}})
    return events


def process_ai_result_side_effects(player_id, age, ai_result, current_event_title, game):
    """处理 AI 事件结果的副作用

    处理 AI 返回结果中的各类副作用，包括：
    1. 因果值（karma）变更
    2. NPC 关系变化
    3. 日记记录
    4. 社交评论生成
    5. 厄运事件标记

    Args:
        player_id: 玩家ID
        age: 当前年龄
        ai_result: AI 返回的结果字典
        current_event_title: 当前事件标题
        game: 游戏状态对象

    Returns:
        dict: 处理副作用后的 ai_result（可能新增 _comments 等字段）
    """
    # 处理因果值变化
    karma_delta = ai_result.get("karma_change", 0)
    if karma_delta != 0:
        update_karma(player_id, karma_delta)

    # 处理NPC关系变化
    relation_change = ai_result.get("relation_change")
    if relation_change and isinstance(relation_change, dict):
        npc_id = relation_change.get("npc_id", "npc_unknown")
        delta = relation_change.get("delta", 0)
        event_text = relation_change.get("event", "")
        update_relation(player_id, npc_id, delta, event_text)

    # 记录日记条目
    log_text = ai_result.get("log", "")
    if log_text:
        year_summary = f"{current_event_title}: {log_text}"
        save_diary_entry(player_id, age, year_summary[:200])

    # 生成社交评论并保存
    event_title = current_event_title
    event_desc = ai_result.get("story", "")[:100]
    event_text_for_comments = f"{event_title} {event_desc}"
    comments = generate_comments(event_text_for_comments, count=3)
    if comments:
        import hashlib
        # 基于玩家ID、年龄和事件标题生成唯一的事件哈希ID
        event_hash = hashlib.md5(f"{player_id}:{age}:{event_title}".encode()).hexdigest()[:12]
        save_comments(event_hash, comments)
        ai_result["_comments"] = comments
        ai_result["_comment_event_id"] = event_hash

    # 处理厄运事件标记（预留扩展）
    if bad_luck := ai_result.get("_bad_luck_event"):
        pass

    return ai_result


def _normalize_ai_result(result: dict) -> dict:
    """标准化 AI 返回结果格式

    将 AI 返回中的 attrChange 和 stateChange 从列表格式合并为字典格式，
    确保下游代码统一处理。

    Args:
        result: AI 返回的原始结果字典

    Returns:
        dict: 标准化后的结果字典
    """
    # 将 attrChange 列表中所有字典合并为单个字典（相同属性值累加）
    if isinstance(result.get("attrChange"), list):
        merged = {}
        for item in result["attrChange"]:
            if isinstance(item, dict):
                for k, v in item.items():
                    merged[k] = merged.get(k, 0) + v
        result["attrChange"] = merged
    # 将 stateChange 列表中所有字典合并为单个字典（后者覆盖前者）
    if isinstance(result.get("stateChange"), list):
        merged = {}
        for item in result["stateChange"]:
            if isinstance(item, dict):
                merged.update(item)
        result["stateChange"] = merged
    money_change = result.get("money_change", 0)
    if money_change:
        try:
            money_change = int(money_change)
        except (ValueError, TypeError):
            money_change = 0
    if money_change != 0:
        ac = result.get("attrChange", {})
        if not isinstance(ac, dict):
            ac = {}
        if "money" not in ac:
            ac["money"] = money_change
        result["attrChange"] = ac
    if "score" in result:
        try:
            result["score"] = int(float(result["score"]))
        except (ValueError, TypeError):
            result["score"] = 0
    _ensure_money_text_alignment(result)
    return result


def _ensure_money_text_alignment(result: dict):
    attr_change = result.get("attrChange", {})
    if not isinstance(attr_change, dict):
        return
    money_delta = attr_change.get("money", 0)
    if not isinstance(money_delta, (int, float)) or money_delta == 0:
        return

    story = result.get("story", "")
    log = result.get("log", "")
    combined = f"{story} {log}"
    if re.search(r"([0-9]+)\s*元", combined) or any(word in combined for word in ["花费", "花了", "损失", "赔了", "赚了", "收入", "支出"]):
        return

    amount = abs(int(money_delta))
    suffix = f"花费了{amount}元。" if money_delta < 0 else f"获得了{amount}元。"
    if isinstance(result.get("story"), str) and result["story"].strip():
        result["story"] = result["story"].rstrip("。") + "，" + suffix
    elif isinstance(result.get("log"), str) and result["log"].strip():
        result["log"] = result["log"].rstrip("。") + "，" + suffix


def parse_ai_json(content: str) -> dict:
    """解析 AI 返回的 JSON 内容

    采用多层容错策略解析 AI 返回的内容：
    1. 直接解析
    2. 提取花括号内的内容后解析
    3. 替换中文引号、移除尾逗号后解析
    4. 自动补全缺失的括号后解析

    Args:
        content: AI 返回的原始文本

    Returns:
        dict: 解析后的结果字典（经 _normalize_ai_result 标准化）

    Raises:
        ValueError: 所有解析策略均失败时抛出
    """
    if not content:
        raise ValueError("AI返回内容为空")
    # 移除 markdown 代码块标记
    content = re.sub(r"```(?:json)?\s*", "", content)
    content = content.strip()
    # 第一轮：直接解析
    try:
        result = json.loads(content)
        return _normalize_ai_result(result)
    except json.JSONDecodeError:
        pass
    # 第二轮：提取花括号内的 JSON 部分
    match = re.search(r"\{[\s\S]*\}", content)
    if match:
        content = match.group(0)
    # 替换中文引号为英文引号
    content = content.replace("\u201c", '"').replace("\u201d", '"')
    content = content.replace("\u2018", "'").replace("\u2019", "'")
    # 移除 JSON 尾部多余逗号（如 {"a": 1,}）
    content = re.sub(r",(\s*[}\]])", r"\1", content)
    # 第三轮：清洗后解析
    try:
        result = json.loads(content)
        return _normalize_ai_result(result)
    except json.JSONDecodeError:
        pass
    # 第四轮：自动补全缺失的右括号
    open_b = content.count("{") - content.count("}")
    open_br = content.count("[") - content.count("]")
    for _ in range(max(0, open_br)):
        content += "]"
    for _ in range(max(0, open_b)):
        content += "}"
    try:
        result = json.loads(content)
        return _normalize_ai_result(result)
    except json.JSONDecodeError:
        raise ValueError("AI返回格式解析失败")


async def call_ai(system_prompt: str, user_prompt: str) -> dict:
    """调用 AI 接口生成事件内容

    支持三种 API 格式：Anthropic、外部代理、标准 OpenAI 兼容。
    内置熔断器保护：当连续失败次数过多时自动返回安全事件。
    最多重试3次，每次间隔1秒。

    Args:
        system_prompt: 系统提示词
        user_prompt: 用户提示词

    Returns:
        dict: AI 生成的结果字典（经解析和标准化）

    Raises:
        ValueError: AI未配置或接口返回错误时抛出
    """
    # 熔断器开启时直接返回安全事件，避免持续请求失败的 API
    if is_circuit_open():
        logger.warning("Circuit breaker open, returning safe event")
        return get_safe_event()

    if not settings.AI_ENDPOINT or not settings.AI_API_KEY:
        raise ValueError("AI未配置")

    # 当前接入的兼容接口会拒绝超过 393216 的 max_tokens。
    # 管理后台可以保留更大的配置值，但实际请求时需要裁剪到可接受范围内，
    # 否则会直接 400，进而把游戏卡在出生背景或事件生成阶段。
    request_max_tokens = max(1, min(int(settings.AI_MAX_TOKENS or 0), 393216))

    # 根据 API 端点判断接口类型
    anthropic = "/anthropic" in settings.AI_ENDPOINT
    external = "/external" in settings.AI_ENDPOINT or "/api/ai" in settings.AI_ENDPOINT

    # Anthropic 格式（Claude 系列模型）
    if anthropic:
        api_url = settings.AI_ENDPOINT if settings.AI_ENDPOINT.endswith("/v1/messages") else settings.AI_ENDPOINT.rstrip("/") + "/v1/messages"
        body = {
            "model": settings.AI_MODEL,
            "max_tokens": request_max_tokens,
            "system": system_prompt,
            "messages": [{"role": "user", "content": [{"type": "text", "text": user_prompt}]}],
        }
        headers = {"Content-Type": "application/json", "x-api-key": settings.AI_API_KEY, "anthropic-version": "2023-06-01"}
    # 外部代理格式（使用 X-API-Key 认证）
    elif external:
        api_url = settings.AI_ENDPOINT
        body = {
            "model": settings.AI_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": settings.AI_TEMPERATURE,
            "max_tokens": request_max_tokens,
        }
        headers = {"Content-Type": "application/json", "X-API-Key": settings.AI_API_KEY}
    # 标准 OpenAI 兼容格式（使用 Bearer Token 认证）
    else:
        api_url = settings.AI_ENDPOINT
        body = {
            "model": settings.AI_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": settings.AI_TEMPERATURE,
            "max_tokens": request_max_tokens,
        }
        if getattr(settings, "AI_ENABLE_THINKING", False):
            body["enable_thinking"] = True
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {settings.AI_API_KEY}"}

    max_retries = 3
    last_error = None
    # 重试循环：最多尝试3次
    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(timeout=90) as client:
                resp = await client.post(api_url, json=body, headers=headers)

            if resp.status_code != 200:
                text = resp.text[:200]
                # 根据状态码给出友好的错误提示
                hint = ""
                if resp.status_code == 404:
                    hint = "（请检查API地址）"
                elif resp.status_code == 401:
                    hint = "（API Key无效）"
                elif resp.status_code == 429:
                    hint = "（请求频率超限）"
                try:
                    await send_log(f"AI调用失败: {resp.status_code}", "error", {"status": resp.status_code})
                except Exception:
                    pass
                record_circuit_failure()
                raise ValueError(f"AI接口返回错误 {resp.status_code}{hint}：{text}")

            data = resp.json()
            # 根据接口类型提取文本内容
            if anthropic:
                text_block = next((b for b in data.get("content", []) if b.get("type") == "text"), None)
                content = text_block.get("text", "") if text_block else ""
            elif external:
                resp_data = data.get("data", {})
                if isinstance(resp_data, dict) and isinstance(resp_data.get("content"), list):
                    text_block = next((b for b in resp_data["content"] if b.get("type") == "text"), None)
                    content = text_block.get("text", "") if text_block else ""
                elif isinstance(resp_data, dict) and isinstance(resp_data.get("choices"), list):
                    content = resp_data["choices"][0].get("message", {}).get("content", "")
                else:
                    content = ""
            else:
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

            result = parse_ai_json(content)
            # 验证 AI 响应格式是否合法
            valid, msg = validate_ai_response(result)
            if not valid:
                logger.warning(f"AI响应验证失败: {msg}, 尝试修复")
                record_circuit_failure()
            else:
                # 验证通过，重置熔断器
                reset_circuit_breaker()
            return result
        # JSON 解析失败：记录失败并重试
        except (ValueError, json.JSONDecodeError) as e:
            last_error = e
            record_circuit_failure()
            if attempt < max_retries - 1:
                import asyncio
                await asyncio.sleep(1)  # 重试前等待1秒
                continue
            # 重试耗尽后，若熔断器开启则返回安全事件
            if is_circuit_open():
                return get_safe_event()
            raise
        # 其他异常：记录失败但不重试，直接抛出
        except Exception as e:
            last_error = e
            record_circuit_failure()
            raise
    raise last_error


async def call_ai_stream(system_prompt: str, user_prompt: str, on_chunk=None) -> dict:
    """以流式方式调用 AI 接口

    对于 Anthropic 和外部代理格式，回退到非流式调用 call_ai；
    对于标准 OpenAI 兼容格式，使用 SSE 流式读取，实时回调每个文本片段。

    Args:
        system_prompt: 系统提示词
        user_prompt: 用户提示词
        on_chunk: 流式回调函数，接收每个文本片段（可选）

    Returns:
        dict: AI 生成的结果字典（经解析和标准化）

    Raises:
        ValueError: AI未配置或接口返回错误时抛出
    """
    if not settings.AI_ENDPOINT or not settings.AI_API_KEY:
        raise ValueError("AI未配置")

    request_max_tokens = max(1, min(int(settings.AI_MAX_TOKENS or 0), 393216))

    anthropic = "/anthropic" in settings.AI_ENDPOINT
    external = "/external" in settings.AI_ENDPOINT or "/api/ai" in settings.AI_ENDPOINT

    # Anthropic 和外部代理不支持流式，回退到非流式调用
    if anthropic or external:
        result = await call_ai(system_prompt, user_prompt)
        if on_chunk:
            on_chunk(json.dumps(result, ensure_ascii=False))
        return result

    # 标准 OpenAI 兼容格式的流式请求
    api_url = settings.AI_ENDPOINT
    body = {
        "model": settings.AI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": settings.AI_TEMPERATURE,
        "max_tokens": request_max_tokens,
        "stream": True,
    }
    if getattr(settings, "AI_ENABLE_THINKING", False):
        body["enable_thinking"] = True
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {settings.AI_API_KEY}"}

    full_content = ""
    async with httpx.AsyncClient(timeout=90) as client:
        async with client.stream("POST", api_url, json=body, headers=headers) as resp:
            if resp.status_code != 200:
                text = (await resp.aread()).decode()[:200]
                raise ValueError(f"AI接口返回错误 {resp.status_code}：{text}")

            # 逐行读取 SSE 数据流
            async for line in resp.aiter_lines():
                line = line.strip()
                if not line or not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                # SSE 流结束标记
                if data_str == "[DONE]":
                    continue
                try:
                    j = json.loads(data_str)
                    # 提取增量文本片段
                    delta = j.get("choices", [{}])[0].get("delta", {}).get("content", "")
                    if delta:
                        full_content += delta
                        # 通过回调实时传递文本片段
                        if on_chunk:
                            if asyncio.iscoroutinefunction(on_chunk):
                                await on_chunk(delta)
                            else:
                                on_chunk(delta)
                except json.JSONDecodeError:
                    pass

    return parse_ai_json(full_content)
