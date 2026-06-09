import uuid
import json
import random
import logging
import re
from datetime import datetime
from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from database import get_db
from models.game import Game, Event
from models.tag_translation import TagTranslation
from services.game_service import (
    WORLD_NAMES, WORLD_ATTRS, WORLD_TOTAL_POINTS,
    DEFAULT_CHOICES, used_events, apply_talent_bonus, ensure_min_choices,
    get_next_age, is_key_event, get_should_draw, get_world_hint,
    call_ai, call_ai_stream, generate_year_events, calculate_init_money,
    build_fortune_and_era_hints, MAINLINE_SWITCH_AGES,
    process_ai_result_side_effects,
    SYSTEM_PROMPT, JSON_TEMPLATE, AGE_CONSTRAINTS,
    draw_talents, refresh_single, MID_GAME_DRAW_AGES,
)
from systems.talent_slots import apply_talent_decay, try_add_talent
from systems.realm import (
    get_stage_full_name, get_lifespan, get_event_interval,
    is_peak_stage, should_breakthrough, calculate_next_event_age,
    get_meditation_text, get_realm_info,
)
from systems.world_system import get_world_year, generate_era_prompt_context
from systems.social import generate_comments
from systems.economy import get_life_points, add_life_points, get_points_reward
from systems.analytics import (
    record_death_cause, record_age_at_death, record_world_played,
    save_diary_entry, generate_deathbed_review,
)
from systems.legacy import (
    save_legacy, get_karma, apply_karma_to_new_game,
    consume_legacy, get_inheritance_bonus,
)
from cache import set_player_online, remove_player_offline, update_leaderboard
from event_matcher import GameContext, calculate_encounter_probability, match_events
from log_service import send_log
from ai_prompts import INIT_STORY_PROMPT_TEMPLATE, STORY_PROMPT_TEMPLATE, ENCOUNTER_PROMPT_TEMPLATE, FINISH_PROMPT_TEMPLATE
from utils import make_resp
from routes.helpers import _apply_attr, _third_person

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/life", tags=["life"])


def _get_client_ip(req: Request) -> str:
    forwarded = req.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return req.client.host if req.client else "unknown"


def _apply_attr(new_attrs, k, v):
    if k not in new_attrs:
        return
    if k == "money":
        new_attrs[k] = new_attrs.get(k, 0) + v
        if new_attrs["money"] <= 0 and new_attrs.get("wealth", 0) > 0:
            new_attrs["wealth"] = max(0, min(new_attrs["wealth"], 2))
    elif k == "health" and v > 0:
        current = new_attrs.get("health", 5)
        if current <= 2:
            prob = 0.5
        elif current <= 3:
            prob = 0.6
        else:
            prob = 0.8
        if random.random() < prob:
            new_attrs[k] = max(0, current + v)
    else:
        new_attrs[k] = max(0, new_attrs.get(k, 0) + v)


def _third_person(text, gender):
    if not text:
        return text
    pronoun = "她" if gender == "女" else "他"
    text = text.replace("你的", f"{pronoun}的")
    text = text.replace("你", pronoun)
    return text


def make_resp(code=200, data=None, msg=""):
    return {"code": code, "data": data, "msg": msg}


def _save_ai_event_to_db(ai_result, world, age, db):
    try:
        next_event = ai_result.get("nextEvent")
        if not next_event or not next_event.get("title"):
            return
        from database import SessionLocal
        save_db = SessionLocal()
        try:
            existing = save_db.query(Event).filter(
                Event.title == next_event["title"],
                Event.world == world,
                Event.is_active == 1,
            ).first()
            if existing:
                return
            choices = next_event.get("choices", [])
            attr_change = ai_result.get("attrChange", {})
            state_change = ai_result.get("stateChange", {})
            tags = ai_result.get("tags", [])
            desc = next_event.get("description", "")
            event_row = Event(
                event_id=f"ai_{world}_{age}_{hash(next_event['title']) % 1000000:06d}",
                world=world,
                age_min=max(0, age - 3),
                age_max=min(100, age + 3),
                title=next_event["title"],
                content=desc,
                description=desc,
                category="ai_generated",
                tags=tags if tags else None,
                type="choice",
                choices=choices if choices else None,
                attr_changes=[attr_change] if attr_change else None,
                money_changes=[ai_result.get("money_change", 0)] if ai_result.get("money_change", 0) else None,
                state_changes=[state_change] if state_change else None,
                rarity="common",
                trigger_weight=80,
                is_active=1,
                era="era:2020s",
            )
            save_db.add(event_row)
            save_db.commit()
        except Exception:
            save_db.rollback()
        finally:
            save_db.close()
    except Exception:
        pass


def _normalize_attrs(attrs):
    if not attrs:
        attrs = {}
    if "money" not in attrs:
        attrs["money"] = 0
    return attrs


PLAIN_PHRASES = ["今天和往常一样", "按部就班", "平淡的一天", "平凡的一天", "又是平凡", "日常修炼", "时光飞逝", "悄然流逝", "波澜不惊", "平平无奇", "岁月静好", "中规中矩", "没有遇到", "修为稳步", "潜心修炼", "闭关苦修", "灵力缓缓", "流年平稳", "命理无大波动", "运势平平", "流年无冲无合", "五行调和", "命局安稳", "平常的一天", "没有什么特别的事", "偶遇", "简单寒暄", "热情叙旧", "休息一下", "聊了聊天"]


def _is_boring_event(event):
    if not event:
        return True
    title = event.get("title", "")
    desc = event.get("description", "")
    text = title + desc
    for phrase in PLAIN_PHRASES:
        if phrase in text:
            return True
    return False


def _get_cached_result(current_event, choice_id, db):
    title = current_event.get("title", "")
    if not title:
        return None
    event_row = db.query(Event).filter(
        Event.title == title,
        Event.is_active == 1,
    ).first()
    if not event_row or not event_row.cached_results:
        return None
    cached = event_row.cached_results.get(choice_id)
    if cached and isinstance(cached, dict):
        return cached
    return None


def _find_event_row(current_event, db):
    if not current_event:
        return None
    event_id = current_event.get("eventId") or current_event.get("sourceEventId")
    if event_id:
        event_row = db.query(Event).filter(
            Event.event_id == event_id,
            Event.is_active == 1,
        ).first()
        if event_row:
            return event_row
    title = current_event.get("title", "")
    if not title:
        return None
    return db.query(Event).filter(
        Event.title == title,
        Event.is_active == 1,
    ).first()


def _event_payload_from_row(event_row, age):
    if not event_row:
        return None
    return _normalize_age_event_payload({
        "age": age,
        "title": event_row.title or "",
        "description": event_row.content or event_row.description or "",
        "choices": event_row.choices or [],
        "eventId": event_row.event_id,
        "sourceEventId": event_row.event_id,
    }, age)


def _event_payload_from_match(event_dict, age):
    if not event_dict:
        return None
    return _normalize_age_event_payload({
        "age": age,
        "title": event_dict.get("title", ""),
        "description": event_dict.get("content", "") or event_dict.get("description", ""),
        "choices": event_dict.get("choices", []),
        "eventId": event_dict.get("event_id") or event_dict.get("id"),
        "sourceEventId": event_dict.get("event_id") or event_dict.get("id"),
    }, age)


def _build_fast_result_log(current_event, choice_text, next_event):
    current_title = (current_event or {}).get("title", "")
    next_title = (next_event or {}).get("title", "")
    if current_title and next_title:
        return f"你选择了「{choice_text}」，{current_title}告一段落，新的波澜也随之而来：{next_title}。"
    if current_title:
        return f"你选择了「{choice_text}」，{current_title}这件事逐渐有了结果。"
    return f"你选择了「{choice_text}」，人生继续向前。"


def _ensure_choice_list(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def _normalize_event_age_text(text, age):
    if not isinstance(text, str) or not text.strip():
        return text
    normalized = text
    normalized = re.sub(r"\d+岁生日", f"{age}岁生日", normalized)
    normalized = re.sub(r"\d+岁的生日", f"{age}岁的生日", normalized)
    normalized = re.sub(r"明天就是你的\d+岁生日", f"明天就是你的{age}岁生日", normalized)
    normalized = re.sub(r"你的\d+岁生日", f"你的{age}岁生日", normalized)
    normalized = re.sub(r"已经\d+岁了", f"已经{age}岁了", normalized)
    normalized = re.sub(r"你都\d+岁了", f"你都{age}岁了", normalized)
    normalized = re.sub(r"你的孩子已经\d+岁了", f"你已经{age}岁了", normalized)
    normalized = normalized.replace("你的孩子", "你")
    return normalized


def _normalize_age_event_payload(event, age):
    event = ensure_min_choices(event)
    if not event:
        return event

    event["title"] = _normalize_event_age_text(event.get("title", ""), age)
    event["description"] = _normalize_event_age_text(event.get("description", ""), age)

    if age <= 3:
        text_blob = f"{event.get('title', '')} {event.get('description', '')}"
        if any(k in text_blob for k in ["发烧", "高烧", "咳嗽", "医院", "急诊", "退烧", "生病", "呕吐"]):
            event["choices"] = [
                {"id": "a", "text": "哇哇大哭", "type": "risky"},
                {"id": "b", "text": "往怀里缩", "type": "conservative"},
                {"id": "c", "text": "迷糊睡去", "type": "normal"},
            ]
            return event

        event["choices"] = [
            {"id": "a", "text": "放声大哭", "type": "risky"},
            {"id": "b", "text": "抓紧大人", "type": "conservative"},
            {"id": "c", "text": "懵懂发呆", "type": "normal"},
        ]
        return event

    if age <= 6:
        adult_decision_keywords = [
            "就医", "住院", "手术", "投资", "创业", "辞职", "面试", "结婚", "离婚",
            "报警", "贷款", "炒股", "签约", "买房", "搬家", "转学", "留学",
        ]
        combined = " ".join((c.get("text") or "") for c in (event.get("choices") or []))
        if any(k in combined for k in adult_decision_keywords):
            event["choices"] = [
                {"id": "a", "text": "点头答应", "type": "normal"},
                {"id": "b", "text": "小声抗拒", "type": "risky"},
                {"id": "c", "text": "躲到身后", "type": "conservative"},
            ]
    return event


def _ending_fields_complete(title_name, score, summary):
    if not isinstance(title_name, str) or not title_name.strip():
        return False
    if not isinstance(summary, str) or not summary.strip():
        return False
    if not isinstance(score, (int, float)) or score <= 0:
        return False
    return True


def _build_finish_timeline_summary(timeline):
    if not timeline:
        return ""
    important = []
    seen = set()
    plain_phrases = ["平淡", "时光飞逝", "悄然流逝", "生活费", "家里为照顾你的成长花费", "家里在你这一年的学习和生活上支出"]
    for item in timeline:
        event = (item or {}).get("event", "")
        age = (item or {}).get("age", "")
        if not event:
            continue
        if any(p in event for p in plain_phrases):
            continue
        key = f"{age}:{event}"
        if key in seen:
            continue
        seen.add(key)
        important.append(f"{age}岁:{event}")
    if len(important) <= 40:
        return "；".join(important)
    head = important[:12]
    middle = important[max(0, len(important)//2 - 8): max(0, len(important)//2 + 8)]
    tail = important[-12:]
    merged = []
    seen2 = set()
    for chunk in (head + middle + tail):
        if chunk in seen2:
            continue
        seen2.add(chunk)
        merged.append(chunk)
    return "；".join(merged)


def _cache_result(current_event, choice_id, ai_result, db):
    title = current_event.get("title", "")
    if not title or not choice_id:
        return
    event_row = db.query(Event).filter(
        Event.title == title,
        Event.is_active == 1,
    ).first()
    if not event_row:
        return
    money_change = ai_result.get("money_change", 0)
    to_cache = {
        "story": ai_result.get("story", ""),
        "log": ai_result.get("log", ""),
        "attrChange": ai_result.get("attrChange", {}),
        "stateChange": ai_result.get("stateChange", {}),
        "money_change": money_change,
        "tags": ai_result.get("tags", []),
        "karma_change": ai_result.get("karma_change", 0),
        "nextEvent": ai_result.get("nextEvent"),
    }
    if not event_row.cached_results:
        event_row.cached_results = {}
    event_row.cached_results[choice_id] = to_cache
    db.commit()


@router.get("/check-ip")
async def check_ip_endpoint(req: Request, db: Session = Depends(get_db)):
    device_id = req.headers.get("X-Device-Id", "")
    if device_id:
        game = db.query(Game).filter(Game.is_finished == 0, Game.device_id == device_id).order_by(Game.updated_at.desc()).first()
    else:
        game = None
    if not game:
        return make_resp(data={"hasOngoing": False})
    return make_resp(data={
        "hasOngoing": True,
        "game": {
            "gameId": game.game_id, "world": game.world, "gender": game.gender,
            "nickname": game.nickname or "", "age": game.age, "phase": game.phase,
            "attrs": _normalize_attrs(game.attrs), "talents": game.talents, "bazi": game.bazi,
            "isFinished": bool(game.is_finished), "background": game.background,
            "timeline": game.timeline, "currentEvent": _normalize_age_event_payload(game.current_event, game.age),
            "lifeState": game.life_state, "categoryWeights": game.category_weights,
            "midGameDraws": game.mid_game_draws,
        },
    })


@router.get("/continue/{game_id}")
async def continue_game_endpoint(game_id: str, db: Session = Depends(get_db)):
    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if game.is_finished:
        return make_resp(400, msg="游戏已结束")
    return make_resp(data={
        "gameId": game.game_id, "world": game.world, "gender": game.gender,
        "nickname": game.nickname or "", "age": game.age, "phase": game.phase,
        "attrs": _normalize_attrs(game.attrs), "talents": game.talents, "bazi": game.bazi,
        "isFinished": bool(game.is_finished), "background": game.background,
        "timeline": game.timeline, "currentEvent": _normalize_age_event_payload(game.current_event, game.age),
        "lifeState": game.life_state, "categoryWeights": game.category_weights,
        "midGameDraws": game.mid_game_draws,
    })


@router.post("/draw-talents")
async def draw_talents_endpoint(req: Request):
    body = await req.json()
    world = body.get("world")
    age = body.get("age", 0)
    if world not in ("modern", "xianxia", "bazi"):
        return make_resp(400, msg="无效世界类型")
    result = draw_talents(world, age)
    logger.info(f"抽取天赋-世界:{world}, 年龄:{age}, 品质:{result.get('rarity')}")
    return make_resp(data=result)


@router.post("/refresh-talent")
async def refresh_talent_endpoint(req: Request):
    body = await req.json()
    world = body.get("world")
    grade = body.get("rarity") or body.get("grade")
    exclude_names = body.get("excludeNames", [])
    is_negative = body.get("isNegative", False)

    if world not in ("modern", "xianxia", "bazi"):
        return make_resp(400, msg="无效世界类型")

    card = refresh_single(world, grade, exclude_names, is_negative)
    if not card:
        return make_resp(400, msg="没有更多可选天赋")
    return make_resp(data={"card": card})


@router.post("/mid-game-draw")
async def mid_game_draw_endpoint(req: Request, db: Session = Depends(get_db)):
    body = await req.json()
    game_id = body.get("gameId")
    age = body.get("age")

    if age not in MID_GAME_DRAW_AGES:
        return make_resp(400, msg=f"{age}岁没有天赋抽取机会")

    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if game.is_finished:
        return make_resp(400, msg="游戏已结束")

    mid_game_draws = game.mid_game_draws or {}
    if isinstance(mid_game_draws, str):
        mid_game_draws = json.loads(mid_game_draws)

    age_key = str(age)
    if mid_game_draws.get(age_key) and mid_game_draws[age_key].get("selected"):
        return make_resp(400, msg=f"{age}岁的天赋已选择", data=mid_game_draws[age_key]["selected"])

    result = draw_talents(game.world, age)

    return make_resp(data={"age": age, "rarity": result["rarity"], "cards": result["cards"], "negative": bool(result.get("negative"))})


@router.post("/mid-game-select")
async def mid_game_select_endpoint(req: Request, db: Session = Depends(get_db)):
    body = await req.json()
    game_id = body.get("gameId")
    age = body.get("age")
    talent = body.get("talent")

    if age not in MID_GAME_DRAW_AGES:
        return make_resp(400, msg="无效年龄")

    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if game.is_finished:
        return make_resp(400, msg="游戏已结束")

    mid_game_draws = game.mid_game_draws or {}
    if isinstance(mid_game_draws, str):
        mid_game_draws = json.loads(mid_game_draws)

    age_key = str(age)
    if mid_game_draws.get(age_key, {}).get("selected"):
        return make_resp(400, msg=f"{age}岁的天赋已选择", data=mid_game_draws[age_key]["selected"])

    if not mid_game_draws.get(age_key):
        result = draw_talents(game.world, age)
        mid_game_draws[age_key] = {"rarity": result["rarity"], "drawn": True, "selected": None, "negative": bool(result.get("negative"))}

    mid_game_draws[age_key]["selected"] = talent
    current_talents = list(game.talents or [])
    current_talents.append(talent)
    game.mid_game_draws = dict(mid_game_draws)
    game.talents = current_talents

    effect = talent.get("effect", {})
    stats_mod = effect.get("stats_mod", {})
    if stats_mod:
        new_attrs = dict(game.attrs) if game.attrs else {}
        for k, v in stats_mod.items():
            if k in new_attrs:
                new_attrs[k] = max(0, new_attrs.get(k, 0) + v)
        game.attrs = new_attrs

    tags_add = effect.get("tags_add", [])
    if tags_add:
        current_state = dict(game.life_state or {})
        player_tags = list(current_state.get("player_tags", []))
        for tag in tags_add:
            if tag not in player_tags:
                player_tags.append(tag)
        current_state["player_tags"] = player_tags
        game.life_state = current_state

    db.commit()

    logger.info(f"游戏中选择天赋-{age}岁: {talent['name']}")
    return make_resp(data={"talents": game.talents, "attrs": game.attrs})


@router.post("/create")
async def create_game_endpoint(req: Request, db: Session = Depends(get_db)):
    body = await req.json()
    world = body.get("world")
    gender = body.get("gender")
    attrs = body.get("attrs", {})
    talents = body.get("talents", [])
    bazi = body.get("bazi")
    nickname = body.get("nickname", "")
    client_ip = _get_client_ip(req)
    device_id = req.headers.get("X-Device-Id", "") or body.get("deviceId", "")

    if device_id:
        existing_ongoing = db.query(Game).filter(Game.device_id == device_id, Game.is_finished == 0).all()
    else:
        existing_ongoing = []
    for eg in existing_ongoing:
        eg.is_finished = 1
        eg.phase = "dead"
        eg.current_event = None

    if world not in ("modern", "xianxia", "bazi"):
        return make_resp(400, msg="无效世界类型")
    if not gender:
        return make_resp(400, msg="请选择性别")

    if world != "bazi":
        total_points = WORLD_TOTAL_POINTS[world]
        default_attrs = WORLD_ATTRS[world]
        s = sum(attrs.get(k, 0) for k in default_attrs)
        if s != total_points:
            return make_resp(400, msg=f"属性点总数必须为{total_points}，当前为{s}")

    game_id = str(uuid.uuid4())
    default_attrs = {"health": 5, "wealth": 5, "intelligence": 5, "family": 5, "appearance": 5} if world == "bazi" else {**attrs}

    karma_result = apply_karma_to_new_game(game_id)
    inheritance = None
    legacy_data = consume_legacy(game_id)
    if legacy_data:
        inheritance = get_inheritance_bonus(legacy_data)

    init_money = 0
    if world != "xianxia":
        first_talent = (talents or [{}])[0]
        grade = first_talent.get("grade", first_talent.get("rarity", "C"))
        if first_talent.get("negative"):
            talent_base_negative = {
                "SS": 500000, "S": 250000, "A": 100000,
                "epic": 250000, "rare": 50000, "common": 5000,
                "B": 50000, "C": 15000, "D": 5000,
            }
            base = talent_base_negative.get(grade, 5000)
            wealth_points = default_attrs.get("wealth", 1)
            init_money = base * max(wealth_points, 1)
        else:
            talent_base_map = {
                "SS": 2000000, "S": 1000000, "A": 500000,
                "epic": 1000000, "rare": 200000, "common": 10000,
                "B": 200000, "C": 50000, "D": 10000,
            }
            base = talent_base_map.get(grade, 10000)
            wealth_points = default_attrs.get("wealth", 1)
            init_money = base * max(wealth_points, 1)

    if inheritance:
        init_money += inheritance.get("money", 0)
        inherited_talents = inheritance.get("talents", [])
        if inherited_talents:
            for it in inherited_talents:
                result = try_add_talent(talents or [], it)
                talents = result["talents"]

    if karma_result.get("attr_penalty"):
        for k in default_attrs:
            if k != "happiness" and isinstance(default_attrs[k], (int, float)):
                default_attrs[k] = max(0, round(default_attrs[k] * 0.5))

    talent_tags = set()
    for t in (talents or []):
        effect = t.get("effect", {})
        for tag in effect.get("tags_add", []):
            talent_tags.add(tag)

    init_life_state = {"in_school": True, "single": True, "player_tags": list(talent_tags)}

    game = Game(
        game_id=game_id, ip=client_ip, device_id=device_id, world=world, gender=gender,
        attrs={**default_attrs, "happiness": 50, "money": init_money}, talents=talents or [],
        bazi=bazi if world == "bazi" else None,
        age=0, phase="birth", is_finished=0, timeline=[],
        current_event=None, nickname=nickname or "",
        life_state=init_life_state,
        category_weights={},
    )
    db.add(game)
    db.commit()
    db.refresh(game)

    set_player_online(game_id, {
        "world": world, "gender": gender, "nickname": nickname,
        "age": 0, "talents": [t.get("name", "") for t in (talents or [])],
        "tags": list(talent_tags),
    })

    logger.info(f"创建游戏-世界:{world}, 性别:{gender}")
    await send_log(f"创建游戏: {world} {gender} {nickname}", "info", {"gameId": game_id, "world": world, "gender": gender, "nickname": nickname})
    return make_resp(data={
        "gameId": game.game_id, "world": game.world, "gender": game.gender,
        "age": game.age, "phase": game.phase, "attrs": game.attrs,
        "talents": game.talents, "bazi": game.bazi, "isFinished": False,
        "nickname": game.nickname,
    })


@router.post("/init-story")
async def init_story_endpoint(req: Request, db: Session = Depends(get_db)):
    from fastapi.responses import StreamingResponse
    from ai_prompts import INIT_STORY_PROMPT_TEMPLATE

    is_stream = req.query_params.get("stream") == "1"
    body = await req.json()
    game_id = body.get("gameId")

    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if game.is_finished:
        return make_resp(400, msg="游戏已结束")
    if game.background:
        return make_resp(400, msg="故事已初始化")

    world_name = WORLD_NAMES[game.world]
    talents_str = "、".join(f"{t['name']}({t.get('grade', t.get('rarity', 'C'))})" for t in (game.talents or []))

    bazi_info = ""
    if game.world == "bazi" and game.bazi:
        b = game.bazi
        bazi_info = f"\n八字：{b.get('yearGan', '')}{b.get('yearZhi', '')}年 {b.get('monthGan', '')}{b.get('monthZhi', '')}月 {b.get('dayGan', '')}{b.get('dayZhi', '')}日 {b.get('hourGan', '')}{b.get('hourZhi', '')}时"

    world_year = get_world_year()
    era_hint = generate_era_prompt_context(world_year)

    user_prompt = INIT_STORY_PROMPT_TEMPLATE.format(
        world_name=world_name, gender=game.gender,
        attrs_json=json.dumps(game.attrs, ensure_ascii=False),
        talents_str=talents_str, bazi_info=bazi_info, era_hint=era_hint,
    )

    if not is_stream:
        try:
            ai_result = await call_ai(SYSTEM_PROMPT, user_prompt)
            game.background = ai_result.get("background", "")
            game.timeline = [{"age": 0, "event": f"出生：{game.background[:80]}..."}]
            game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.commit()
            return make_resp(data={"background": game.background})
        except Exception as e:
            return make_resp(500, msg=str(e))

    async def full_stream():
        collected_chunks = []
        try:
            ai_result = await call_ai_stream(
                SYSTEM_PROMPT, user_prompt,
                on_chunk=lambda c: collected_chunks.append(c),
            )
            game.background = ai_result.get("background", "")
            game.timeline = [{"age": 0, "event": f"出生：{game.background[:80]}..."}]
            game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.commit()
            for c in collected_chunks:
                yield f"event: chunk\ndata: {json.dumps({'text': c}, ensure_ascii=False)}\n\n"
            result_data = json.dumps({"background": game.background}, ensure_ascii=False)
            yield f"event: result\ndata: {result_data}\n\n"
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'msg': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(full_stream(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    })


@router.post("/choose")
async def choose_endpoint(req: Request, db: Session = Depends(get_db)):
    from fastapi.responses import StreamingResponse
    from ai_prompts import STORY_PROMPT_TEMPLATE, ENCOUNTER_PROMPT_TEMPLATE

    is_stream = req.query_params.get("stream") == "1"
    body = await req.json()
    game_id = body.get("gameId")
    choice_id = body.get("choiceId")
    custom_choice = body.get("customChoice")

    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if game.is_finished:
        return make_resp(400, msg="游戏已结束")

    world_name = WORLD_NAMES[game.world]
    world_hint = get_world_hint(game.world)
    talents_str = "、".join(f"{t['name']}({t.get('grade', t.get('rarity', 'C'))})" for t in (game.talents or []))
    prev_age = game.age

    def get_random_encounter(db_session, world, exclude_id):
        import random as _rand
        q = db_session.query(Game).filter(
            Game.is_finished == 1, Game.score > 0, Game.game_id != exclude_id
        )
        if world in ("modern", "xianxia", "bazi"):
            q = q.filter(Game.world == world)
        cnt = q.count()
        if cnt == 0:
            return None
        g = q.offset(_rand.randint(0, cnt - 1)).limit(1).first()
        talents_str_enc = "、".join(t["name"] for t in (g.talents or []))
        summary = (g.ending_summary or "")[:150]
        return {
            "gender": g.gender, "age": g.age, "attrs": g.attrs,
            "talents": talents_str_enc, "titleName": g.ending_title_name or "",
            "nickname": g.nickname or "", "summary": summary, "gameId": g.game_id,
        }

    async def do_choose_logic():
        nonlocal game

        if not game.current_event:
            first_age = 1
            first_ctx = GameContext(
                age=first_age, attrs=game.attrs or {}, talents=game.talents or [],
                life_state=game.life_state or {}, world=game.world,
            )
            first_ctx._used_events = used_events
            first_event = match_events(first_ctx, top_n=1, event_type="choice")
            if first_event:
                timeline = list(game.timeline or [])
                timeline.append({"age": first_age, "event": "你满1岁了，开始第一次认真回应这个世界。", "attrChange": {}})
                game.timeline = timeline
                game.age = first_age
                game.phase = "playing"
                game.current_event = _event_payload_from_match(first_event, first_age)
                game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                db.commit()
                if first_event.get("id"):
                    used_events.add(first_event.get("id"))
                return {
                    "gameId": game.game_id, "age": game.age, "phase": game.phase,
                    "log": timeline[-1]["event"], "attrs": game.attrs,
                    "attrChange": {}, "timeline": game.timeline,
                    "nextEvent": game.current_event, "isFinished": False,
                    "shouldDrawTalent": get_should_draw(game.mid_game_draws, 0, game.age),
                    "comments": [],
                    "playerTags": list((game.life_state or {}).get("player_tags", [])),
                }
            attrs_str = json.dumps(game.attrs, ensure_ascii=False)
            bg_str = game.background or "普通家庭"

            json_template = json.dumps({"log": f"你{first_age}岁了", "attrChange": {}, "isDead": False, "nextEvent": {"age": first_age, "title": "标题", "description": "描述", "choices": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}, {"id": "c", "text": "C"}]}}, ensure_ascii=False)
            user_prompt = f"【{world_name}】你，{game.gender}性，{first_age}岁，属性{attrs_str}\n出生背景：{bg_str}\n根据出生背景，生成{first_age}岁时发生的第一个事件（标题+描述30字内+3选项每项5字内），并计算属性变化。事件必须从幼儿视角描述。\n\nJSON：{json_template}"

            ai_result = await call_ai(SYSTEM_PROMPT, user_prompt)
            attr_change = ai_result.get("attrChange", {})
            world_attrs = WORLD_ATTRS.get(game.world, {})
            attr_change = {k: v for k, v in attr_change.items() if k in world_attrs or k == "money"}

            decayed_talents = apply_talent_decay(game.talents or [], first_age)
            new_attrs = dict(game.attrs) if game.attrs else {}
            if "money" not in new_attrs:
                new_attrs["money"] = 0
            t_bonus = apply_talent_bonus(decayed_talents, attr_change)
            merged = dict(attr_change)
            for k, v in t_bonus.items():
                merged[k] = merged.get(k, 0) + v
            for k, v in merged.items():
                if k in new_attrs:
                    _apply_attr(new_attrs, k, v)

            timeline = list(game.timeline or [])
            timeline.append({"age": first_age, "event": ai_result.get("log", ""), "attrChange": merged})

            process_ai_result_side_effects(game.game_id, first_age, ai_result, "出生", game)

            state_change = ai_result.get("stateChange", {})
            if state_change:
                current_state = dict(game.life_state or {})
                player_tags = list(current_state.get("player_tags", []))
                if isinstance(state_change, dict):
                    to_add = state_change.get("add", [])
                    to_remove = state_change.get("remove", [])
                    for s in to_add:
                        current_state[s] = True
                        if s not in player_tags:
                            player_tags.append(s)
                    for s in to_remove:
                        current_state.pop(s, None)
                        if s in player_tags:
                            player_tags.remove(s)
                else:
                    current_state.update(state_change)
                current_state["player_tags"] = player_tags
                game.life_state = current_state

            game.attrs = new_attrs
            game.timeline = timeline
            game.age = first_age
            game.phase = "playing"
            next_ev = _normalize_age_event_payload(ai_result.get("nextEvent"), first_age)
            if _is_boring_event(next_ev):
                next_ev = {"age": first_age, "title": f"{first_age}岁的第一天", "description": "新的生活开始了，面对未知的世界你既兴奋又紧张。", "choices": DEFAULT_CHOICES}
            game.current_event = next_ev
            game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.commit()

            return {
                "gameId": game.game_id, "age": game.age, "phase": game.phase,
                "log": ai_result.get("log", ""), "attrs": game.attrs,
                "attrChange": merged, "timeline": game.timeline,
                "nextEvent": game.current_event, "isFinished": False,
                "shouldDrawTalent": get_should_draw(game.mid_game_draws, 0, game.age),
                "comments": ai_result.get("_comments", []),
                "playerTags": list((game.life_state or {}).get("player_tags", [])),
            }

        raw_current_event = game.current_event or {}
        raw_choice_texts = [(c or {}).get("text", "") for c in (raw_current_event.get("choices") or [])]
        current_event = _normalize_age_event_payload(dict(raw_current_event), game.age) or raw_current_event
        normalized_choice_texts = [(c or {}).get("text", "") for c in (current_event.get("choices") or [])]
        low_age_choices_rewritten = game.age <= 6 and raw_choice_texts != normalized_choice_texts
        game.current_event = current_event
        choice_text = custom_choice
        if not choice_text and current_event.get("choices"):
            for c in current_event["choices"]:
                if c["id"] == choice_id:
                    choice_text = c["text"]
                    break
        if not choice_text:
            choice_text = choice_id or ""

        timeline = list(game.timeline or [])
        new_attrs = dict(game.attrs) if game.attrs else {}
        if "money" not in new_attrs:
            new_attrs["money"] = 0
        attr_change = {}

        next_age = get_next_age(game.age)

        fortune_hint, era_hint, fortune_data, bad_luck_event = build_fortune_and_era_hints(game.game_id, next_age, game.world)

        decayed_talents = apply_talent_decay(game.talents or [], next_age)
        use_ai = is_key_event(game.age, next_age)
        current_event_row = _find_event_row(current_event, db)
        current_cached_result = None if low_age_choices_rewritten else _get_cached_result(current_event, choice_id, db)

        ctx = GameContext(
            age=next_age, attrs=new_attrs, talents=game.talents or [],
            life_state=game.life_state or {}, world=game.world,
        )
        ctx._used_events = used_events

        matched_event = match_events(ctx, top_n=1, event_type="choice") if random.random() < 0.7 else None
        matched_is_death = False
        if matched_event:
            matched_tags = matched_event.get("tags", []) or []
            matched_category = matched_event.get("category", "")
            matched_is_death = "category:death" in matched_tags or matched_category == "死亡"

        if matched_event:
            choices = matched_event.get("choices", [])

            recent_timeline = "；".join(f"{t['age']}岁:{t['event']}" for t in (game.timeline or [])[-8:])
            attrs_str = json.dumps(new_attrs, ensure_ascii=False)
            matched_title = matched_event.get("title", "")
            matched_content = matched_event.get("content", "")
            matched_choices_str = "、".join(f"「{c['text']}」" for c in choices)
        else:
            recent_timeline = "；".join(f"{t['age']}岁:{t['event']}" for t in (game.timeline or [])[-8:])
            attrs_str = json.dumps(new_attrs, ensure_ascii=False)
            matched_title = ""
            matched_content = ""
            matched_choices_str = ""
        hinted_db_money_change = 0
        if not use_ai and not current_cached_result and matched_event:
            if current_event_row and current_event_row.choices:
                choice_idx = None
                for ci, c in enumerate(current_event_row.choices or []):
                    if c.get("id") == choice_id:
                        choice_idx = ci
                        break
                if choice_idx is not None:
                    attr_changes_list = _ensure_choice_list(current_event_row.attr_changes)
                    if choice_idx < len(attr_changes_list):
                        db_attr_change = attr_changes_list[choice_idx] or {}
                        for k, v in db_attr_change.items():
                            if k in new_attrs:
                                _apply_attr(new_attrs, k, v)
                                attr_change[k] = attr_change.get(k, 0) + v
                    money_changes_list = _ensure_choice_list(current_event_row.money_changes)
                    if choice_idx < len(money_changes_list):
                        db_money_change = money_changes_list[choice_idx] or 0
                        if db_money_change:
                            _apply_attr(new_attrs, "money", db_money_change)
                            attr_change["money"] = attr_change.get("money", 0) + db_money_change
                    state_changes_list = _ensure_choice_list(current_event_row.state_changes)
                    if choice_idx < len(state_changes_list):
                        db_state_change = state_changes_list[choice_idx] or {}
                        current_state = dict(game.life_state or {})
                        player_tags = list(current_state.get("player_tags", []))
                        for s in db_state_change.get("add", []):
                            current_state[s] = True
                            if s not in player_tags:
                                player_tags.append(s)
                        for s in db_state_change.get("remove", []):
                            current_state.pop(s, None)
                            if s in player_tags:
                                player_tags.remove(s)
                        current_state["player_tags"] = player_tags
                        game.life_state = current_state

            fast_log = _build_fast_result_log(current_event, choice_text, matched_event)
            timeline.append({"age": next_age, "event": fast_log, "attrChange": attr_change})
            year_events = generate_year_events(decayed_talents, game.world, next_age, game.life_state, db=db)
            for evt in year_events:
                evt_attr = evt.get("attr", {})
                for k, v in evt_attr.items():
                    if k in new_attrs:
                        _apply_attr(new_attrs, k, v)
                timeline.append({"age": next_age, "event": evt["text"], "attrChange": evt_attr})
            if bad_luck_event:
                money_loss = -random.randint(50, 500)
                timeline.append({"age": next_age, "event": f"倒霉透顶：{bad_luck_event}", "attrChange": {"money": money_loss}})
                _apply_attr(new_attrs, "money", money_loss)
            game.attrs = new_attrs
            game.timeline = timeline
            game.age = next_age
            game.phase = "playing"
            next_event_payload = _event_payload_from_match(matched_event, next_age)
            game.current_event = next_event_payload
            game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.commit()
            if matched_event and matched_event.get("id"):
                used_events.add(matched_event.get("id"))
            return {
                "gameId": game.game_id, "age": game.age, "phase": game.phase,
                "log": fast_log, "attrs": game.attrs,
                "attrChange": attr_change, "timeline": game.timeline,
                "nextEvent": game.current_event, "isFinished": False,
                "shouldDrawTalent": get_should_draw(game.mid_game_draws, prev_age, game.age),
                "fortune": fortune_data,
                "comments": [],
                "playerTags": list((game.life_state or {}).get("player_tags", [])),
            }
        xianxia_hint = "适当推进修炼境界。" if game.world == "xianxia" else ""
        health_hint = ""
        current_health = new_attrs.get("health", 5)
        if current_health <= 2:
            health_hint = f"\n【紧急】玩家health极低({current_health})！必须生成与健康相关的事件（体检、治疗、休养、运动等恢复类，或熬夜、酗酒、冒险等继续损伤类），让玩家自主选择改善或恶化健康。"
        elif current_health <= 3:
            health_hint = f"\n【警告】玩家health偏低({current_health})，优先生成与健康恢复相关的事件。"

        player_tags_list = list((game.life_state or {}).get("player_tags", []))
        player_tags_str = "、".join(player_tags_list) if player_tags_list else "无"

        encounter = None
        encounter_prompt = ""
        encounter_rule = ""

        enc_prob = calculate_encounter_probability(ctx)
        if random.random() < enc_prob:
            current_state = game.life_state or {}
            met_encounters = current_state.get("met_encounters", {})

            if met_encounters and random.random() < 0.5:
                enc_keys = list(met_encounters.keys())
                random.shuffle(enc_keys)
                for enc_id in enc_keys:
                    enc_info = met_encounters[enc_id]
                    enc_lifespan = enc_info["lifespan"]
                    enc_appear_age = enc_info["appear_age"]
                    age_diff = enc_appear_age - enc_info["first_meet_age"]
                    enc_die_at_player_age = enc_lifespan - age_diff

                    if next_age > enc_die_at_player_age:
                        del met_encounters[enc_id]
                        continue

                    enc_game = db.query(Game).filter(Game.game_id == enc_id).first()
                    if not enc_game:
                        del met_encounters[enc_id]
                        continue

                    enc_gender = enc_game.gender
                    enc_talents = "、".join(t["name"] for t in (enc_game.talents or []))
                    enc_title = enc_game.ending_title_name or ""
                    enc_nickname = enc_game.nickname or ""
                    enc_summary = (enc_game.ending_summary or "")[:150]
                    enc_name = enc_nickname or enc_title or "神秘人"
                    enc_current_age = next_age + age_diff

                    encounter_prompt = ENCOUNTER_PROMPT_TEMPLATE.format(
                        location="路上",
                        player_a_profile=f"姓名：{enc_name}，{enc_gender}性，{enc_current_age}岁，天赋：{enc_talents}，称号：{enc_title}",
                    )
                    encounter_rule = "\n【他人世界偶遇】你这一年遇到了另一位玩家的人生投影。你必须把这次偶遇写进本轮结果，并且 nextEvent 必须直接围绕这次偶遇展开，给出真正可互动的三个选项，其中至少一个是主动建立关系或深入接触，禁止只是旁观提到后切去无关主线。若偶遇产生长期影响，请在 relation_change、stateChange 或 tags 中体现。"
                    break
                game.life_state = current_state
            else:
                encounter = get_random_encounter(db, game.world, game.game_id)
                if encounter:
                    enc_id = encounter["gameId"]
                    enc_lifespan = encounter["age"]
                    if enc_lifespan <= next_age:
                        encounter = None
                    else:
                        already_met = enc_id in (met_encounters or {})
                        enc_gender = encounter["gender"]
                        enc_talents = encounter["talents"]
                        enc_title = encounter["titleName"]
                        enc_nickname = encounter.get("nickname", "")
                        enc_summary = encounter["summary"]
                        enc_name = enc_nickname or enc_title or "神秘人"
                        enc_appear_age = max(1, enc_lifespan // 2 + random.randint(-3, 3))
                        age_diff = enc_appear_age - next_age
                        enc_die_at_player_age = enc_lifespan - age_diff

                        if next_age > enc_die_at_player_age:
                            encounter = None
                        elif already_met:
                            encounter = None
                            encounter_prompt = ENCOUNTER_PROMPT_TEMPLATE.format(
                                location="街上",
                                player_a_profile=f"姓名：{enc_name}，{enc_gender}性，{enc_appear_age}岁，天赋：{enc_talents}，称号：{enc_title}，简介：{enc_summary[:100]}",
                            )
                            encounter_rule = "\n【他人世界偶遇】你这一年遇到了另一位玩家的人生投影。你必须把这次偶遇写进本轮结果，并且 nextEvent 必须直接围绕这次偶遇展开，给出真正可互动的三个选项，其中至少一个是主动建立关系或深入接触，禁止只是旁观提到后切去无关主线。若偶遇产生长期影响，请在 relation_change、stateChange 或 tags 中体现。"
                        else:
                            if "met_encounters" not in current_state:
                                current_state["met_encounters"] = {}
                            current_state["met_encounters"][enc_id] = {
                                "first_meet_age": next_age,
                                "lifespan": enc_lifespan,
                                "appear_age": enc_appear_age,
                                "card_shown": True,
                            }
                            game.life_state = current_state
                            encounter_prompt = ENCOUNTER_PROMPT_TEMPLATE.format(
                                location="街上",
                                player_a_profile=f"姓名：{enc_name}，{enc_gender}性，{enc_appear_age}岁，天赋：{enc_talents}，称号：{enc_title}，简介：{enc_summary[:100]}",
                            )
                            encounter_rule = "\n【他人世界偶遇】你这一年遇到了另一位玩家的人生投影。你必须把这次偶遇写进本轮结果，并且 nextEvent 必须直接围绕这次偶遇展开，给出真正可互动的三个选项，其中至少一个是主动建立关系或深入接触，禁止只是旁观提到后切去无关主线。若偶遇产生长期影响，请在 relation_change、stateChange 或 tags 中体现。"

        db_event_prompt = ""
        if matched_event:
            db_event_prompt = f"\n【数据库事件触发】{matched_title}：{matched_content}\n可选选项：{matched_choices_str}\n你选择了「{choice_text}」，请基于此事件和选择，叙写剧情并计算属性变化。"

            attr_changes_list = _ensure_choice_list(matched_event.get("attr_changes"))
            money_changes_list = _ensure_choice_list(matched_event.get("money_changes"))
            state_changes_list = _ensure_choice_list(matched_event.get("state_changes"))
            choice_idx = None
            for ci, c in enumerate(choices):
                if c.get("id") == choice_id:
                    choice_idx = ci
                    break
            if choice_idx is not None and choice_idx < len(attr_changes_list):
                db_attr_change = attr_changes_list[choice_idx]
                if db_attr_change:
                    for k, v in db_attr_change.items():
                        if k in new_attrs:
                            _apply_attr(new_attrs, k, v)
                            attr_change[k] = attr_change.get(k, 0) + v
            if choice_idx is not None and choice_idx < len(money_changes_list):
                hinted_db_money_change = money_changes_list[choice_idx] or 0
            if choice_idx is not None and choice_idx < len(state_changes_list):
                db_state_change = state_changes_list[choice_idx]
                if db_state_change:
                    cur_state = dict(game.life_state or {})
                    p_tags = list(cur_state.get("player_tags", []))
                    to_add = db_state_change.get("add", [])
                    to_remove = db_state_change.get("remove", [])
                    for s in to_add:
                        cur_state[s] = True
                        if s not in p_tags:
                            p_tags.append(s)
                    for s in to_remove:
                        cur_state.pop(s, None)
                        if s in p_tags:
                            p_tags.remove(s)
                    cur_state["player_tags"] = p_tags
                    game.life_state = cur_state

        ai_result = _get_cached_result(current_event, choice_id, db)
        if not ai_result:
            user_prompt = STORY_PROMPT_TEMPLATE.format(
                player_stats_json=attrs_str,
                current_event_title=current_event['title'],
                player_choice_text=choice_text,
                age=next_age,
                world_name=world_name,
                json_template=JSON_TEMPLATE,
                fortune_hint=fortune_hint,
                era_hint=era_hint,
            )

            full_prompt = f"""【{world_name}】{world_hint}
你，{game.gender}性，{next_age}岁，属性{attrs_str}，天赋：{talents_str}
当前状态：{player_tags_str}
最近履历：{recent_timeline}
上事件：{current_event['title']}
你的选择：{choice_text}

{fortune_hint}
{era_hint}

【分两步完成】
第一步：根据你的选择，叙写一段60-80字的剧情，描述选择后发生的事情和你的感受，结果输出在 story 和 log 字段中。
第二步：生成下一个事件（标题+描述30字内+3选项每项5字内），这个事件必须与你的选择有因果关系或承接关系（如选择"去面试"则下一事件"入职第一天"），绝不能完全无关。
计算属性变化(至少1项,-2到+2)。{xianxia_hint}{health_hint}
年龄超75或health<=0可触发死亡。
【重要】story/log文中若提到金钱数额，attrChange.money必须与文中金额完全一致，不能是0！禁止生成平淡无冲突的事件，每个选项必须有本质区别。
【重要】如果选择导致了人生状态变化（如结婚、离婚、生子、就业、失业、入学、毕业等），必须在stateChange中用add/remove标明。常用状态：single, married, divorced, has_child, in_school, has_job, unemployed, retired, pregnant, sick, injured, in_love。
【重要】nextEvent必须与当前选择有承接关系，如选了"努力学习"则下一事件是考试相关，选了"去医院"则下一事件是治疗相关，选了"辞职"则下一事件是找工作相关。禁止生成与当前选择毫无关联的事件。
{AGE_CONSTRAINTS}
{db_event_prompt}
{encounter_prompt}
{encounter_rule}

JSON：{JSON_TEMPLATE}"""

            ai_result = await call_ai(SYSTEM_PROMPT, full_prompt)
            _cache_result(current_event, choice_id, ai_result, db)
        ai_attr_change = ai_result.get("attrChange", {})
        world_attrs = WORLD_ATTRS.get(game.world, {})
        ai_attr_change = {k: v for k, v in ai_attr_change.items() if k in world_attrs or k == "money"}

        t_bonus = apply_talent_bonus(decayed_talents, ai_attr_change)
        merged_attr_change = dict(ai_attr_change)
        for k, v in t_bonus.items():
            merged_attr_change[k] = merged_attr_change.get(k, 0) + v
        if hinted_db_money_change and "money" not in ai_attr_change:
            _apply_attr(new_attrs, "money", hinted_db_money_change)
            attr_change["money"] = attr_change.get("money", 0) + hinted_db_money_change
        for k, v in ai_attr_change.items():
            if k in new_attrs:
                _apply_attr(new_attrs, k, v)
                attr_change[k] = v
        for k, v in t_bonus.items():
            if k in new_attrs:
                _apply_attr(new_attrs, k, v)
                attr_change[k] = attr_change.get(k, 0) + v

        state_change = ai_result.get("stateChange", {})
        if state_change:
            cur_state = dict(game.life_state or {})
            player_tags = list(cur_state.get("player_tags", []))
            if isinstance(state_change, dict):
                to_add = state_change.get("add", [])
                to_remove = state_change.get("remove", [])
                for s in to_add:
                    cur_state[s] = True
                    if s not in player_tags:
                        player_tags.append(s)
                for s in to_remove:
                    cur_state.pop(s, None)
                    if s in player_tags:
                        player_tags.remove(s)
            else:
                cur_state.update(state_change)
            cur_state["player_tags"] = player_tags
            game.life_state = cur_state

        new_tags = ai_result.get("tags", [])
        if new_tags:
            cur_state = dict(game.life_state or {})
            player_tags = list(cur_state.get("player_tags", []))
            for nt in new_tags:
                if nt not in player_tags:
                    player_tags.append(nt)
            cur_state["player_tags"] = player_tags
            game.life_state = cur_state

        event_tags = current_event.get("tags", []) or (matched_event.get("tags", []) if matched_event else [])
        if event_tags:
            weights = dict(game.category_weights or {})
            for tag in event_tags:
                weights[tag] = weights.get(tag, 0) + 1
            game.category_weights = weights

        process_ai_result_side_effects(game.game_id, next_age, ai_result, current_event['title'], game)

        comments = generate_comments(f"{matched_title} {matched_content[:100]}" if matched_event else current_event.get('title', ''), count=3)

        save_diary_entry(game.game_id, next_age, f"{current_event['title']} → {matched_title}"[:200] if matched_event else current_event['title'][:200])

        ai_log = ai_result.get("story") or ai_result.get("log", "")
        if not ai_log:
            ai_log = _build_fast_result_log(current_event, choice_text, ai_result.get("nextEvent"))
        if ai_log:
            timeline.append({"age": next_age, "event": ai_log, "attrChange": attr_change})
        choice_entry = {"age": next_age, "event": f"你选择了「{choice_text}」"}
        insert_idx = len(timeline)
        for i in range(len(timeline) - 1, -1, -1):
            if timeline[i].get("age") == next_age:
                insert_idx = i
        timeline.insert(insert_idx, choice_entry)

        year_events = generate_year_events(decayed_talents, game.world, next_age, game.life_state, db=db)
        for evt in year_events:
            evt_attr = evt.get("attr", {})
            for k, v in evt_attr.items():
                if k in new_attrs: _apply_attr(new_attrs, k, v)
            timeline.append({"age": next_age, "event": evt["text"], "attrChange": evt_attr})

        if bad_luck_event:
            timeline.append({"age": next_age, "event": f"倒霉透顶：{bad_luck_event}", "attrChange": {"money": -random.randint(50, 500)}})
            _apply_attr(new_attrs, "money", -random.randint(50, 500))

        if ai_result.get("isDead") or new_attrs.get("health", 1) <= 0 or matched_is_death:
            death_cause = ai_result.get("death_cause", "意外")
            ai_log_text = ai_result.get("story") or ai_result.get("log", "")
            if matched_is_death and matched_content:
                death_desc = f"{matched_title}——{matched_content}"
                if not ai_log_text:
                    ai_log_text = death_desc
                if death_cause == "意外":
                    death_cause = matched_title
            elif ai_log_text:
                death_desc = ai_log_text
            else:
                death_desc = "你的生命走到了尽头..."
            if not timeline or timeline[-1].get("age") != next_age or timeline[-1].get("event") != death_desc:
                timeline.append({"age": next_age, "event": death_desc})
            timeline.append({"age": next_age, "event": "你的生命走到了尽头..."})
            record_death_cause(death_cause)
            record_age_at_death(next_age)
            record_world_played(game.world)
            save_legacy(game.game_id, {
                "age": next_age, "attrs": new_attrs,
                "ending_title_name": game.ending_title_name or "",
                "death_cause": death_cause,
                "karma": get_karma(game.game_id),
                "talents": game.talents or [],
                "nickname": game.nickname or "",
                "score": 0,
            })
            deathbed = generate_deathbed_review(game.game_id)
            timeline.append({"age": next_age, "event": deathbed[:200]})

            game.is_finished = 1
            game.current_event = None
            game.ending_title = "人生落幕"
            game.phase = "dead"
            game.age = next_age
        else:
            raw_next_event = ai_result.get("nextEvent")
            next_event_is_death = False
            death_cause = ai_result.get("death_cause", "意外")
            if raw_next_event:
                raw_choices = raw_next_event.get("choices")
                next_event_tags = raw_next_event.get("tags") or []
                if (raw_choices is not None and len(raw_choices) == 0) or raw_next_event.get("type") == "ending" or any("category:death" in (t or "") for t in next_event_tags):
                    next_event_is_death = True
            if next_event_is_death:
                next_ev_title = raw_next_event.get("title", "") if raw_next_event else ""
                next_ev_desc = raw_next_event.get("description", "") if raw_next_event else ""
                death_desc = f"{next_ev_title}——{next_ev_desc}" if next_ev_desc else (next_ev_title or "你的生命走到了尽头...")
                if death_cause == "意外":
                    death_cause = next_ev_title or "意外"
                if not timeline or timeline[-1].get("age") != next_age or timeline[-1].get("event") != death_desc:
                    timeline.append({"age": next_age, "event": death_desc})
                timeline.append({"age": next_age, "event": "你的生命走到了尽头..."})
                record_death_cause(death_cause)
                record_age_at_death(next_age)
                record_world_played(game.world)
                save_legacy(game.game_id, {
                    "age": next_age, "attrs": new_attrs,
                    "ending_title_name": game.ending_title_name or "",
                    "death_cause": death_cause,
                    "karma": get_karma(game.game_id),
                    "talents": game.talents or [],
                    "nickname": game.nickname or "",
                    "score": 0,
                })
                deathbed = generate_deathbed_review(game.game_id)
                timeline.append({"age": next_age, "event": deathbed[:200]})
                game.is_finished = 1
                game.current_event = None
                game.ending_title = "人生落幕"
                game.phase = "dead"
                game.age = next_age
            else:
                next_ev = _normalize_age_event_payload(raw_next_event, next_age)
                if _is_boring_event(next_ev):
                    if matched_event and not matched_is_death:
                        next_ev = _normalize_age_event_payload({
                            "age": next_age, "title": matched_title,
                            "description": matched_content, "choices": choices,
                        }, next_age)
                    else:
                        fallback = match_events(ctx, top_n=1, event_type="choice")
                        if fallback:
                            next_ev = _normalize_age_event_payload({
                                "age": next_age, "title": fallback.get("title", ""),
                                "description": fallback.get("content", ""),
                                "choices": fallback.get("choices", []),
                            }, next_age)
                            used_events.add(fallback.get("id", ""))
                        else:
                            next_ev = None
                game.current_event = next_ev
                if not game.current_event:
                    last_resort = match_events(ctx, top_n=1, event_type="choice")
                    if last_resort:
                        game.current_event = _normalize_age_event_payload({
                            "age": next_age,
                            "title": last_resort.get("title", ""),
                            "description": last_resort.get("content", ""),
                            "choices": last_resort.get("choices", []),
                        }, next_age)
                    elif current_event and current_event.get("title") and current_event.get("choices"):
                        game.current_event = _normalize_age_event_payload({
                            "age": next_age,
                            "title": current_event.get("title", ""),
                            "description": current_event.get("description", ""),
                            "choices": current_event.get("choices", []),
                        }, next_age)
                if game.current_event:
                    game.current_event["age"] = next_age
                game.age = next_age
                game.phase = "playing"

        game.attrs = new_attrs
        game.timeline = timeline
        game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.commit()

        if matched_event:
            used_events.add(matched_event["id"])

        _save_ai_event_to_db(ai_result, game.world, next_age, db)

        player_tags_list = list((game.life_state or {}).get("player_tags", []))

        result = {
            "gameId": game.game_id, "age": game.age, "phase": game.phase,
            "log": ai_result.get("log", matched_title), "attrs": game.attrs,
            "attrChange": attr_change, "timeline": game.timeline,
            "nextEvent": None if game.is_finished else game.current_event,
            "isFinished": bool(game.is_finished),
            "shouldDrawTalent": None if game.is_finished else get_should_draw(game.mid_game_draws, prev_age, game.age),
            "fortune": fortune_data,
            "comments": comments,
            "playerTags": player_tags_list,
        }
        if encounter:
            enc_current_age = None
            if "met_encounters" in (game.life_state or {}):
                enc_info = game.life_state["met_encounters"].get(encounter.get("gameId"))
                if enc_info:
                    age_diff = enc_info["appear_age"] - enc_info["first_meet_age"]
                    enc_current_age = next_age + age_diff

            result["encounter"] = {
                "titleName": encounter["titleName"],
                "nickname": encounter.get("nickname", ""),
                "gender": encounter["gender"],
                "talents": encounter["talents"],
                "summary": _third_person(encounter["summary"], encounter["gender"]),
                "currentAge": enc_current_age,
            }
        return result

    if not is_stream:
        try:
            result = await do_choose_logic()
            return make_resp(data=result)
        except Exception as e:
            logger.error(f"choose error: {e}")
            return make_resp(500, msg=str(e))

    async def full_stream():
        chunk_sent = []
        try:
            def send_chunk(c):
                chunk_sent.append(c)

            result = await do_choose_logic()

            for c in chunk_sent:
                yield f"event: chunk\ndata: {json.dumps({'text': c}, ensure_ascii=False)}\n\n"

            yield f"event: result\ndata: {json.dumps(result, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'msg': str(e)}, ensure_ascii=False)}\n\n"

    return StreamingResponse(full_stream(), media_type="text/event-stream", headers={
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    })


@router.post("/finish")
async def finish_endpoint(req: Request, db: Session = Depends(get_db)):
    from ai_prompts import FINISH_PROMPT_TEMPLATE
    from models.game import GameRecord

    body = await req.json()
    game_id = body.get("gameId")

    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if not game.is_finished:
        return make_resp(400, msg="游戏尚未结束")

    if game.ending_summary and _ending_fields_complete(game.ending_title_name, game.score, game.ending_summary):
        return make_resp(data={
            "ending": {
                "title": game.ending_title, "cause": f"享年{game.age}岁",
                "score": game.score, "summary": game.ending_summary,
                "title_name": game.ending_title_name,
                "personality_analysis": game.personality_analysis,
            },
            "finalAttrs": game.attrs, "timeline": game.timeline,
        })

    world_name = WORLD_NAMES[game.world]
    talents_str = "、".join(f"{t['name']}({t.get('grade', t.get('rarity', 'C'))})" for t in (game.talents or []))
    recent_timeline = _build_finish_timeline_summary(game.timeline or [])

    user_prompt = FINISH_PROMPT_TEMPLATE.format(
        world_name=world_name, gender=game.gender, age=game.age,
        attrs_json=json.dumps(game.attrs, ensure_ascii=False),
        talents_str=talents_str, timeline_str=recent_timeline,
    )

    try:
        ai_result = None
        for _ in range(3):
            candidate = await call_ai(SYSTEM_PROMPT, user_prompt)
            candidate_summary = candidate.get("summary", "")
            candidate_title_name = candidate.get("title_name", "")
            candidate_score = candidate.get("score", 0)
            if _ending_fields_complete(candidate_title_name, candidate_score, candidate_summary):
                ai_result = candidate
                break
        if ai_result is None:
            raise ValueError("AI结局生成不完整，请重试")
        game.ending_summary = ai_result.get("summary", "")
        game.ending_title_name = ai_result.get("title_name", "")
        game.score = ai_result.get("score", 0)
        game.personality_analysis = ai_result.get("personality_analysis", "")
        game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.commit()

        death_cause = ai_result.get("death_cause", "自然老死")

        existing_record = db.query(GameRecord).filter(GameRecord.game_id == game.game_id).first()
        if not existing_record:
            important_events = [t for t in (game.timeline or []) if t.get("event") and not any(p in t.get("event", "") for p in ["平淡", "时光飞逝", "生活费"])]
            db.add(GameRecord(
                game_id=game.game_id, world=game.world, nickname=game.nickname or "",
                gender=game.gender, final_attrs=game.attrs, talents=game.talents,
                death_age=game.age, death_cause=death_cause,
                score=game.score or 0, ending_title=game.ending_title,
                ending_title_name=game.ending_title_name or "",
                ending_summary=game.ending_summary, personality_analysis=game.personality_analysis,
                timeline_summary=important_events[-30:],
            ))
            db.commit()

        save_legacy(game.game_id, {
            "age": game.age, "attrs": game.attrs,
            "ending_title_name": game.ending_title_name or "",
            "death_cause": death_cause,
            "karma": get_karma(game.game_id),
            "talents": game.talents or [],
            "nickname": game.nickname or "",
            "score": game.score or 0,
        })

        reward = get_points_reward("finish_game")
        if game.score and game.score >= 70:
            reward += get_points_reward("high_score", {"score": game.score})
        add_life_points(game.game_id, reward)

        update_leaderboard(game.world, game.nickname or "匿名", game.score or 0)

        logger.info(f"游戏结束-享年{game.age}岁, 评分:{game.score}")
        await send_log(f"游戏结束: {game.nickname or '匿名'} 享年{game.age}岁 评分{game.score}", "info", {"gameId": game.game_id, "age": game.age, "score": game.score})

        remove_player_offline(game.game_id)

        return make_resp(data={
            "ending": {
                "title": game.ending_title, "cause": f"享年{game.age}岁",
                "score": game.score, "summary": game.ending_summary,
                "title_name": game.ending_title_name,
                "personality_analysis": game.personality_analysis,
                "death_cause": death_cause,
            },
            "finalAttrs": game.attrs, "timeline": game.timeline,
            "points_earned": reward,
            "total_points": get_life_points(game.game_id),
        })
    except Exception as e:
        return make_resp(500, msg=str(e))


@router.post("/restart")
async def restart_endpoint(req: Request, db: Session = Depends(get_db)):
    body = await req.json()
    game_id = body.get("gameId")

    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")

    game.is_finished = 1
    game.phase = "dead"
    game.current_event = None
    game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    db.commit()

    used_events.clear()

    logger.info(f"放弃游戏-世界:{game.world}, 年龄:{game.age}")
    return make_resp(data={
        "gameId": game.game_id, "isFinished": True,
    })


@router.get("/history")
async def get_history_endpoint(req: Request, db: Session = Depends(get_db)):
    page = int(req.query_params.get("page", "1"))
    page_size = int(req.query_params.get("pageSize", "20"))
    query = db.query(Game).order_by(Game.created_at.desc())
    total = query.count()
    rows = query.offset((page - 1) * page_size).limit(page_size).all()
    return make_resp(data={
        "list": [{
            "gameId": g.game_id, "world": g.world, "gender": g.gender,
            "age": g.age, "isFinished": bool(g.is_finished), "score": g.score,
            "endingTitleName": g.ending_title_name, "nickname": g.nickname or "",
            "createdAt": g.created_at,
        } for g in rows],
        "total": total, "page": page, "pageSize": page_size,
    })


@router.get("/history/{game_id}")
async def get_history_detail_endpoint(game_id: str, db: Session = Depends(get_db)):
    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="记录不存在")
    return make_resp(data={
        "gameId": game.game_id, "world": game.world,
        "gender": game.gender, "attrs": game.attrs, "talents": game.talents,
        "bazi": game.bazi, "age": game.age, "phase": game.phase,
        "isFinished": bool(game.is_finished), "timeline": game.timeline,
        "background": game.background, "score": game.score,
        "endingTitle": game.ending_title, "endingTitleName": game.ending_title_name,
        "endingSummary": game.ending_summary, "personalityAnalysis": game.personality_analysis,
        "nickname": game.nickname or "", "createdAt": game.created_at,
    })


@router.delete("/history/{game_id}")
async def delete_history_endpoint(game_id: str, db: Session = Depends(get_db)):
    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="记录不存在")
    db.delete(game)
    db.commit()
    logger.info(f"删除游戏记录:{game_id}")
    return make_resp(msg="删除成功")


@router.get("/mainlines/{world}")
async def get_mainlines_endpoint(world: str):
    if world not in ("modern", "xianxia", "bazi"):
        return make_resp(400, msg="无效世界类型")
    mainlines = DEFAULT_MAINLINES.get(world, [])
    return make_resp(data={"mainlines": mainlines})


@router.get("/mainline-switch-ages")
async def get_mainline_switch_ages_endpoint():
    return make_resp(data={"switchAges": MAINLINE_SWITCH_AGES})


@router.get("/leaderboard")
async def leaderboard_endpoint(req: Request, db: Session = Depends(get_db)):
    world = req.query_params.get("world", "")
    sort_by = req.query_params.get("sort", "score")
    limit = min(int(req.query_params.get("limit", "50")), 100)

    query = db.query(Game).filter(Game.is_finished == 1)
    if world in ("modern", "xianxia", "bazi"):
        query = query.filter(Game.world == world)

    sort_map = {
        "score": Game.score.desc(),
        "age": Game.age.desc(),
    }
    order = sort_map.get(sort_by, Game.score.desc())
    rows = query.order_by(order, Game.created_at.desc()).limit(limit).all()

    return make_resp(data={
        "list": [{
            "gameId": g.game_id, "world": g.world, "gender": g.gender,
            "age": g.age, "score": g.score or 0,
            "attrs": g.attrs, "talents": g.talents,
            "endingTitleName": g.ending_title_name,
            "endingSummary": g.ending_summary,
            "nickname": g.nickname or "",
            "createdAt": g.created_at,
        } for g in rows],
    })


@router.get("/random-character")
async def random_character_endpoint(req: Request, db: Session = Depends(get_db)):
    world = req.query_params.get("world", "")
    exclude_id = req.query_params.get("excludeId", "")

    query = db.query(Game).filter(Game.is_finished == 1, Game.score > 0)
    if world in ("modern", "xianxia", "bazi"):
        query = query.filter(Game.world == world)
    if exclude_id:
        query = query.filter(Game.game_id != exclude_id)

    count = query.count()
    if count == 0:
        return make_resp(data=None)

    import random as _rand
    offset = _rand.randint(0, count - 1)
    g = query.offset(offset).limit(1).first()

    talents_str = "、".join(t["name"] for t in (g.talents or []))
    timeline_summary = "；".join(f"{t['age']}岁:{t['event'][:30]}" for t in (g.timeline or [])[-8:])

    return make_resp(data={
        "gameId": g.game_id, "world": g.world, "gender": g.gender,
        "age": g.age, "score": g.score or 0,
        "attrs": g.attrs, "talents": talents_str,
        "endingTitleName": g.ending_title_name,
        "endingSummary": g.ending_summary[:100] if g.ending_summary else "",
        "timelineSummary": timeline_summary,
    })


@router.get("/shop")
async def shop_endpoint(req: Request):
    force = req.query_params.get("refresh") == "1"
    shop = get_shop_items(force_refresh=force)
    return make_resp(data=shop)


@router.post("/shop/buy")
async def shop_buy_endpoint(req: Request):
    body = await req.json()
    player_id = body.get("gameId", "")
    item_index = body.get("itemIndex", 0)
    result = purchase_shop_item(player_id, item_index)
    if not result.get("success"):
        return make_resp(400, msg=result.get("msg", "购买失败"))
    return make_resp(data=result)


@router.get("/points/{game_id}")
async def points_endpoint(game_id: str):
    points = get_life_points(game_id)
    return make_resp(data={"points": points})


@router.get("/legacy/{game_id}")
async def legacy_endpoint(game_id: str):
    legacy = get_legacy(game_id)
    if not legacy:
        return make_resp(data=None)
    return make_resp(data=legacy)


@router.get("/diary/{game_id}")
async def diary_endpoint(game_id: str, req: Request):
    limit = int(req.query_params.get("limit", "50"))
    entries = get_diary_entries(game_id, limit=limit)
    return make_resp(data={"entries": entries})


@router.get("/fortune/{game_id}/{age}")
async def fortune_endpoint(game_id: str, age: int):
    fortune = get_year_fortune(game_id, age)
    return make_resp(data=fortune)


@router.get("/relations/{game_id}")
async def relations_endpoint(game_id: str):
    relationships = get_all_relationships(game_id)
    return make_resp(data={"relationships": relationships})


@router.get("/stats")
async def stats_endpoint():
    stats = get_all_stats()
    return make_resp(data=stats)
