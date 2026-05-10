import random
import json
import httpx
import re
import logging
from config import settings
from log_service import send_log
from cache import (
    get_talents_by_age, get_talent_by_id, get_all_events,
    get_event_by_id, update_event_in_redis, update_leaderboard,
    set_player_online, get_player_online, remove_player_offline,
    get_all_online_players, set_player_state, get_player_state,
)
from event_matcher import GameContext, match_events, get_death_event, calculate_encounter_probability
from ai_prompts import (
    SYSTEM_PROMPT, STORY_PROMPT_TEMPLATE, ENCOUNTER_PROMPT_TEMPLATE,
    INIT_STORY_PROMPT_TEMPLATE, FINISH_PROMPT_TEMPLATE,
    FIRST_EVENT_PROMPT_TEMPLATE, JSON_TEMPLATE, DIARY_PROMPT_TEMPLATE,
)
from validators import validate_ai_response, sanitize_ai_json
from data.talent_data import ALL_TALENTS, TALENT_GRADES, AGE_GROUPS
from systems.talent_slots import (
    try_add_talent, apply_talent_decay, get_active_talent_effects, MAX_TALENT_SLOTS,
)
from systems.world_system import (
    get_world_year, generate_era_prompt_context,
)
from systems.legacy import (
    save_legacy, get_legacy, get_karma, update_karma,
    apply_karma_to_new_game, get_inheritance_bonus,
)
from systems.economy import (
    get_life_points, add_life_points, get_points_reward, get_shop_items, purchase_shop_item,
)
from systems.social import generate_comments, save_comments
from systems.analytics import (
    record_death_cause, record_age_at_death, record_world_played,
    save_diary_entry, generate_deathbed_review,
)
from systems.relationship import update_relation, get_relation, check_relation_triggers
from systems.fortune import init_year_fortune, get_year_fortune, get_fortune_prompt_hint, should_trigger_bad_luck
from validators import record_circuit_failure, reset_circuit_breaker, is_circuit_open, get_safe_event

logger = logging.getLogger(__name__)

WORLD_NAMES = {"modern": "现代都市", "xianxia": "凡人修仙", "bazi": "八字世界"}

WORLD_ATTRS = {
    "modern": {"health": 0, "wealth": 0, "intelligence": 0, "appearance": 0, "social": 0},
    "xianxia": {"health": 0, "strength": 0, "intelligence": 0, "luck": 0},
}

WORLD_TOTAL_POINTS = {"modern": 15, "xianxia": 12}

MID_GAME_DRAW_AGES = [6, 10, 18, 28, 38, 48, 58, 68]

MAINLINE_SWITCH_AGES = [18, 25, 35, 50, 65]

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

AGE_CONSTRAINTS = """【年龄阶段约束】
- **0-6岁（幼儿期）**：被动事件为主，家庭教育、启蒙、天真童年。禁止投资/创业/恋爱。
- **7-12岁（童年期）**：学校生活、友谊、探索兴趣。禁止投资/创业/恋爱。
- **13-17岁（青春期）**：学业压力、青春烦恼、升学选择、校园生活、叛逆行为。
- **18-25岁（青年期）**：高考、大学、初恋、职业选择、独立生活、参军等。
- **26-35岁（成年期）**：事业发展、恋爱结婚、生子育儿。
- **36-50岁（中年期）**：事业巅峰、家庭责任、财富积累、中年危机。
- **51-65岁（中老年期）**：职业稳定、子女教育、健康关注、退休规划。
- **66-80岁（老年期）**：退休生活、健康问题、家族传承。

【属性变化规则】
- 每次至少1项属性变化，变化幅度-2到+2。
- 金钱变化独立于属性变化，幅度50-5000。
- 冒险/违法选项：money大幅波动，health或social必须有负面惩罚。
- 保守/学习选项：属性稳定小幅增长（+1或+2）。"""

used_events: set = set()


def pick_grade():
    r = random.random()
    cumulative = 0
    for grade, info in TALENT_GRADES.items():
        cumulative += info["weight"]
        if r <= cumulative:
            return grade
    return "C"


def draw_talents(world: str, age: int = 0):
    age_group = _get_age_group(age)
    is_negative = random.random() < 0.5
    cards = get_talents_by_age(world, age_group, "negative" if is_negative else "positive", count=3)

    if not cards:
        all_groups = ALL_TALENTS.get(world, {})
        group_data = all_groups.get(age_group, {})
        polarity = "negative" if is_negative else "positive"
        fallback = group_data.get(polarity, [])
        if fallback:
            cards = random.sample(fallback, min(3, len(fallback)))
            for c in cards:
                c["revealed"] = False
                c["refreshed"] = False

    for c in cards:
        c.setdefault("grade", "C")
        c.setdefault("negative", is_negative)

    return {
        "rarity": cards[0].get("grade", "C") if cards else "C",
        "cards": cards,
        "negative": is_negative,
    }


def refresh_single(world: str, grade: str, exclude_names: list, is_negative: bool):
    pool_data = get_talent_by_id(world, "")
    all_talent_data = ALL_TALENTS.get(world, {})
    candidates = []
    for age_group, polarity_groups in all_talent_data.items():
        polarity = "negative" if is_negative else "positive"
        for t in polarity_groups.get(polarity, []):
            if t.get("grade") == grade and t.get("name") not in exclude_names:
                candidates.append(t)
    if not candidates:
        for age_group, polarity_groups in all_talent_data.items():
            polarity = "negative" if is_negative else "positive"
            for t in polarity_groups.get(polarity, []):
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
    bonus = {}
    if not talents or not attr_change:
        return bonus
    for talent in talents:
        effect = talent.get("effect", {})
        stats_mod = effect.get("stats_mod", {})
        for attr, val in stats_mod.items():
            if val > 0 and attr_change.get(attr, 0) > 0:
                bonus[attr] = bonus.get(attr, 0) + 1
            elif val < 0 and attr_change.get(attr, 0) < 0:
                bonus[attr] = bonus.get(attr, 0) - 1
    return bonus


def ensure_min_choices(event):
    if not event or not event.get("choices"):
        return event
    if len(event["choices"]) >= 2:
        return event
    defaults = [
        {"id": "a", "text": "坦然接受"},
        {"id": "b", "text": "主动改变"},
        {"id": "c", "text": "顺其自然"},
    ]
    existing = {c["id"] for c in event["choices"]}
    for d in defaults:
        if len(event["choices"]) >= 3:
            break
        if d["id"] not in existing:
            event["choices"].append(d)
    return event


def get_next_age(current_age):
    return current_age + 1


def is_key_event(current_age, next_age):
    return random.random() < 0.30


def get_should_draw(mid_game_draws, prev_age, next_age):
    if isinstance(mid_game_draws, str):
        mid_game_draws = json.loads(mid_game_draws)
    if not mid_game_draws:
        mid_game_draws = {}
    for draw_age in MID_GAME_DRAW_AGES:
        if draw_age > prev_age and draw_age <= next_age and not mid_game_draws.get(str(draw_age)):
            return draw_age
    return None


def get_world_hint(world):
    if world == "xianxia":
        return "修仙世界：事件围绕修炼/境界/门派/灵宝/仙缘。属性含义：health=体质、strength=战力、intelligence=悟性、luck=气运。"
    if world == "bazi":
        return "八字世界：事件结合八字命理/运势起伏，融入传统命理元素。"
    return "现代都市世界：事件贴近现实生活。"


def generate_year_events(talents, world, age, life_state, num=2, db=None):
    events = []
    ctx = GameContext(
        age=age,
        attrs={},
        talents=talents,
        life_state=life_state,
        world=world,
    )
    ctx._used_events = used_events

    matched = match_events(ctx, top_n=1, event_type="any")
    if matched:
        events.append({
            "text": f"{matched.get('title', '')}：{matched.get('content', '')[:60]}",
            "attr": matched.get("attr_changes", [{}])[0] if matched.get("attr_changes") else {},
        })
        used_events.add(matched["id"])
    else:
        events.append({"text": "平淡的一年悄然过去。", "attr": {}})

    if age > 0:
        cost = 1000
        if age <= 6:
            cost = 500
        elif age <= 18:
            cost = 800
        elif age <= 22:
            cost = 1200
        elif age <= 60:
            cost = 1500
        else:
            cost = 1000
        events.append({"text": f"你的成长过程中花费了生活费{cost}元。", "attr": {"money": -cost}})
    return events


def build_fortune_and_era_hints(player_id, age, world):
    fortune_data = init_year_fortune(player_id, age)
    fortune_hint = get_fortune_prompt_hint(fortune_data)
    world_year = get_world_year() + (age - 0)
    era_hint = generate_era_prompt_context(world_year)
    bad_luck_event = None
    if should_trigger_bad_luck(fortune_data):
        from systems.fortune import get_mercury_retro_event
        bad_luck_event = get_mercury_retro_event(age)
    return fortune_hint, era_hint, fortune_data, bad_luck_event


def process_ai_result_side_effects(player_id, age, ai_result, current_event_title, game):
    karma_delta = ai_result.get("karma_change", 0)
    if karma_delta != 0:
        update_karma(player_id, karma_delta)

    relation_change = ai_result.get("relation_change")
    if relation_change and isinstance(relation_change, dict):
        npc_id = relation_change.get("npc_id", "npc_unknown")
        delta = relation_change.get("delta", 0)
        event_text = relation_change.get("event", "")
        update_relation(player_id, npc_id, delta, event_text)

    log_text = ai_result.get("log", "")
    if log_text:
        year_summary = f"{current_event_title}: {log_text}"
        save_diary_entry(player_id, age, year_summary[:200])

    event_title = current_event_title
    event_desc = ai_result.get("story", "")[:100]
    event_text_for_comments = f"{event_title} {event_desc}"
    comments = generate_comments(event_text_for_comments, count=3)
    if comments:
        import hashlib
        event_hash = hashlib.md5(f"{player_id}:{age}:{event_title}".encode()).hexdigest()[:12]
        save_comments(event_hash, comments)
        ai_result["_comments"] = comments
        ai_result["_comment_event_id"] = event_hash

    if bad_luck := ai_result.get("_bad_luck_event"):
        pass

    return ai_result


def get_db_event_with_choices(db, world, age, life_state=None):
    ctx = GameContext(
        age=age,
        attrs={},
        talents=[],
        life_state=life_state or {},
        world=world,
    )
    ctx._used_events = used_events
    matched = match_events(ctx, top_n=1, event_type="choice")
    if not matched:
        return None

    choices = matched.get("choices", [])
    attr_changes = matched.get("attr_changes", [{}] * len(choices))
    return {
        "log": matched.get("title", ""),
        "attrChange": attr_changes[0] if attr_changes else {},
        "isDead": False,
        "nextEvent": {
            "age": age,
            "title": matched.get("title", ""),
            "description": matched.get("content", ""),
            "choices": choices,
        },
        "from_db": True,
    }


def _normalize_ai_result(result: dict) -> dict:
    if isinstance(result.get("attrChange"), list):
        merged = {}
        for item in result["attrChange"]:
            if isinstance(item, dict):
                for k, v in item.items():
                    merged[k] = merged.get(k, 0) + v
        result["attrChange"] = merged
    if isinstance(result.get("stateChange"), list):
        merged = {}
        for item in result["stateChange"]:
            if isinstance(item, dict):
                merged.update(item)
        result["stateChange"] = merged
    return result


def parse_ai_json(content: str) -> dict:
    if not content:
        raise ValueError("AI返回内容为空")
    try:
        result = json.loads(content)
        return _normalize_ai_result(result)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{[\s\S]*\}", content)
    if match:
        content = match.group(0)
    content = content.replace("\u201c", '"').replace("\u201d", '"')
    content = content.replace("\u2018", "'").replace("\u2019", "'")
    content = re.sub(r",(\s*[}\]])", r"\1", content)
    try:
        result = json.loads(content)
        return _normalize_ai_result(result)
    except json.JSONDecodeError:
        pass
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
    if is_circuit_open():
        logger.warning("Circuit breaker open, returning safe event")
        return get_safe_event()

    if not settings.AI_ENDPOINT or not settings.AI_API_KEY:
        raise ValueError("AI未配置")

    anthropic = "/anthropic" in settings.AI_ENDPOINT
    external = "/external" in settings.AI_ENDPOINT or "/api/ai" in settings.AI_ENDPOINT

    if anthropic:
        api_url = settings.AI_ENDPOINT if settings.AI_ENDPOINT.endswith("/v1/messages") else settings.AI_ENDPOINT.rstrip("/") + "/v1/messages"
        body = {
            "model": settings.AI_MODEL,
            "max_tokens": settings.AI_MAX_TOKENS,
            "system": system_prompt,
            "messages": [{"role": "user", "content": [{"type": "text", "text": user_prompt}]}],
        }
        headers = {"Content-Type": "application/json", "x-api-key": settings.AI_API_KEY, "anthropic-version": "2023-06-01"}
    elif external:
        api_url = settings.AI_ENDPOINT
        body = {
            "model": settings.AI_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": settings.AI_TEMPERATURE,
            "max_tokens": settings.AI_MAX_TOKENS,
        }
        headers = {"Content-Type": "application/json", "X-API-Key": settings.AI_API_KEY}
    else:
        api_url = settings.AI_ENDPOINT
        body = {
            "model": settings.AI_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": settings.AI_TEMPERATURE,
            "max_tokens": settings.AI_MAX_TOKENS,
        }
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {settings.AI_API_KEY}"}

    max_retries = 3
    last_error = None
    for attempt in range(max_retries):
        try:
            async with httpx.AsyncClient(timeout=90) as client:
                resp = await client.post(api_url, json=body, headers=headers)

            if resp.status_code != 200:
                text = resp.text[:200]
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
            if anthropic:
                text_block = next((b for b in data.get("content", []) if b.get("type") == "text"), None)
                content = text_block.get("text", "") if text_block else ""
            elif external:
                resp_data = data.get("data", {})
                if isinstance(resp_data, dict) and isinstance(resp_data.get("content"), list):
                    text_block = next((b for b in resp_data["content"] if b.get("type") == "text"), None)
                    content = text_block.get("text", "") if text_block else ""
                else:
                    content = ""
            else:
                content = data.get("choices", [{}])[0].get("message", {}).get("content", "")

            result = parse_ai_json(content)
            valid, msg = validate_ai_response(result)
            if not valid:
                logger.warning(f"AI响应验证失败: {msg}, 尝试修复")
                record_circuit_failure()
            else:
                reset_circuit_breaker()
            return result
        except (ValueError, json.JSONDecodeError) as e:
            last_error = e
            record_circuit_failure()
            if attempt < max_retries - 1:
                import asyncio
                await asyncio.sleep(1)
                continue
            if is_circuit_open():
                return get_safe_event()
            raise
        except Exception as e:
            last_error = e
            record_circuit_failure()
            raise
    raise last_error


async def call_ai_stream(system_prompt: str, user_prompt: str, on_chunk=None) -> dict:
    if not settings.AI_ENDPOINT or not settings.AI_API_KEY:
        raise ValueError("AI未配置")

    anthropic = "/anthropic" in settings.AI_ENDPOINT
    external = "/external" in settings.AI_ENDPOINT or "/api/ai" in settings.AI_ENDPOINT

    if anthropic or external:
        result = await call_ai(system_prompt, user_prompt)
        if on_chunk:
            on_chunk(json.dumps(result, ensure_ascii=False))
        return result

    api_url = settings.AI_ENDPOINT
    body = {
        "model": settings.AI_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": settings.AI_TEMPERATURE,
        "max_tokens": settings.AI_MAX_TOKENS,
        "stream": True,
    }
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {settings.AI_API_KEY}"}

    full_content = ""
    async with httpx.AsyncClient(timeout=90) as client:
        async with client.stream("POST", api_url, json=body, headers=headers) as resp:
            if resp.status_code != 200:
                text = (await resp.aread()).decode()[:200]
                raise ValueError(f"AI接口返回错误 {resp.status_code}：{text}")

            async for line in resp.aiter_lines():
                line = line.strip()
                if not line or not line.startswith("data:"):
                    continue
                data_str = line[5:].strip()
                if data_str == "[DONE]":
                    continue
                try:
                    j = json.loads(data_str)
                    delta = j.get("choices", [{}])[0].get("delta", {}).get("content", "")
                    if delta:
                        full_content += delta
                        if on_chunk:
                            await on_chunk(delta)
                except json.JSONDecodeError:
                    pass

    return parse_ai_json(full_content)
