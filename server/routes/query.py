import uuid
import json
import random
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from database import get_db
from models.game import Game
from services.game_service import (
    draw_talents, refresh_single, WORLD_NAMES, WORLD_ATTRS,
    WORLD_TOTAL_POINTS, AGE_CONSTRAINTS, MID_GAME_DRAW_AGES,
    MAINLINE_SWITCH_AGES, DEFAULT_MAINLINES,
    used_events, apply_talent_bonus, ensure_min_choices, get_next_age,
    is_key_event, get_should_draw, get_world_hint, call_ai, call_ai_stream,
    generate_year_events, build_fortune_and_era_hints,
    process_ai_result_side_effects,
    SYSTEM_PROMPT, JSON_TEMPLATE,
)
from systems.talent_slots import apply_talent_decay, try_add_talent
from systems.world_system import get_world_year
from systems.legacy import (
    save_legacy, get_legacy, get_karma, update_karma,
    apply_karma_to_new_game, consume_legacy, get_inheritance_bonus,
)
from systems.economy import get_life_points, add_life_points, get_points_reward, get_shop_items, purchase_shop_item
from systems.social import generate_comments, save_comments, get_comments
from systems.analytics import (
    record_death_cause, record_age_at_death, record_world_played,
    save_diary_entry, get_diary_entries, generate_deathbed_review, get_all_stats,
)
from systems.relationship import update_relation, get_relation, get_all_relationships, check_relation_triggers
from systems.fortune import init_year_fortune, get_year_fortune, should_trigger_bad_luck
from cache import (
    set_player_online, remove_player_offline, get_all_online_players,
    update_leaderboard,
)
from event_matcher import GameContext, calculate_encounter_probability
from log_service import send_log

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/life", tags=["life"])


def _apply_attr(new_attrs, k, v):
    if k not in new_attrs:
        return
    if k == "money":
        new_attrs[k] = new_attrs.get(k, 0) + v
        if new_attrs["money"] <= 0 and new_attrs.get("wealth", 0) > 0:
            new_attrs["wealth"] = max(0, min(new_attrs["wealth"], 2))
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
    if mid_game_draws.get(age_key):
        return make_resp(400, msg=f"{age}岁的天赋已经抽取过了", data=mid_game_draws[age_key])

    result = draw_talents(game.world, age)
    mid_game_draws[age_key] = {"rarity": result["rarity"], "drawn": True, "selected": None, "negative": bool(result.get("negative"))}
    game.mid_game_draws = mid_game_draws
    db.commit()

    logger.info(f"游戏中抽卡-{age}岁, 品质:{result['rarity']}")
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
    if not mid_game_draws.get(age_key) or not mid_game_draws[age_key].get("drawn"):
        result = draw_talents(game.world, age)
        mid_game_draws[age_key] = {"rarity": result["rarity"], "drawn": True, "selected": None, "negative": bool(result.get("negative"))}
        game.mid_game_draws = mid_game_draws
        db.commit()
    if mid_game_draws[age_key].get("selected"):
        return make_resp(400, msg=f"{age}岁的天赋已选择", data=mid_game_draws[age_key]["selected"])

    mid_game_draws[age_key]["selected"] = talent
    current_talents = game.talents or []
    current_talents.append(talent)
    game.mid_game_draws = mid_game_draws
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
        if first_talent.get("negative"):
            init_money = 0
        else:
            grade = first_talent.get("grade", first_talent.get("rarity", "C"))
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

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    game = Game(
        game_id=game_id, world=world, name="你", gender=gender,
        attrs={**default_attrs, "happiness": 50, "money": init_money}, talents=talents or [],
        bazi=bazi if world == "bazi" else None,
        age=0, phase="birth", is_finished=0, timeline=[],
        current_event=None, user_id=None, nickname=nickname or "",
        life_state=init_life_state,
        category_weights={},
        created_at=now, updated_at=now,
    )
    db.add(game)
    db.commit()
    db.refresh(game)

    talent_tags = set()
    for t in (talents or []):
        effect = t.get("effect", {})
        for tag in effect.get("tags_add", []):
            talent_tags.add(tag)

    init_life_state = {"in_school": True, "single": True, "player_tags": list(talent_tags)}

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
            attrs_str = json.dumps(game.attrs, ensure_ascii=False)
            bg_str = game.background or "普通家庭"

            fortune_hint, era_hint, fortune_data, bad_luck_event = build_fortune_and_era_hints(game.game_id, first_age, game.world)

            json_template = json.dumps({"log": f"时光飞逝,你{first_age}岁了", "attrChange": {}, "isDead": False, "nextEvent": {"age": first_age, "title": "标题", "description": "描述", "choices": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}, {"id": "c", "text": "C"}]}}, ensure_ascii=False)
            user_prompt = STORY_PROMPT_TEMPLATE.format(
                player_stats_json=attrs_str,
                current_event_title="出生",
                player_choice_text="开始人生",
                age=first_age,
                world_name=world_name,
                json_template=json_template,
                fortune_hint=fortune_hint,
                era_hint=era_hint,
            )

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
            for a in range(0, first_age):
                year_events = generate_year_events(game.talents, game.world, a, game.life_state, db=db)
                for evt in year_events:
                    evt_attr = evt.get("attr", {})
                    for k, v in evt_attr.items():
                        if k in new_attrs:
                            _apply_attr(new_attrs, k, v)
                    timeline.append({"age": a, "event": evt["text"], "attrChange": evt_attr})
            timeline.append({"age": first_age, "event": ai_result.get("log", ""), "attrChange": merged})

            process_ai_result_side_effects(game.game_id, first_age, ai_result, "出生", game)

            game.attrs = new_attrs
            game.timeline = timeline
            game.age = first_age
            game.current_event = ensure_min_choices(ai_result.get("nextEvent"))
            game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.commit()

            return {
                "gameId": game.game_id, "age": game.age, "phase": game.phase,
                "log": ai_result.get("log", ""), "attrs": game.attrs,
                "attrChange": merged, "timeline": game.timeline,
                "nextEvent": game.current_event, "isFinished": False,
                "shouldDrawTalent": get_should_draw(game.mid_game_draws, 0, game.age),
                "fortune": fortune_data,
                "comments": ai_result.get("_comments", []),
            }

        current_event = game.current_event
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
        result_log = f'你选择了"{choice_text}"。'
        attr_change = {}
        loop_count = 0

        while loop_count < 10:
            loop_count += 1
            next_age = get_next_age(game.age)

            use_ai = is_key_event(game.age, next_age)

            fortune_hint, era_hint, fortune_data, bad_luck_event = build_fortune_and_era_hints(game.game_id, next_age, game.world)

            decayed_talents = apply_talent_decay(game.talents or [], next_age)

            year_events = generate_year_events(decayed_talents, game.world, next_age, game.life_state, db=db)
            for evt in year_events:
                evt_attr = evt.get("attr", {})
                for k, v in evt_attr.items():
                    if k in new_attrs:
                        _apply_attr(new_attrs, k, v)
                timeline.append({"age": next_age, "event": evt["text"], "attrChange": evt_attr})

            if bad_luck_event:
                timeline.append({"age": next_age, "event": f"倒霉透顶：{bad_luck_event}", "attrChange": {"money": -random.randint(50, 500)}})
                _apply_attr(new_attrs, "money", -random.randint(50, 500))

            if next_age > 80 or (next_age > 75 and random.random() < 0.3) or new_attrs.get("health", 1) <= 0:
                if new_attrs.get("health", 1) <= 0:
                    new_attrs["health"] = 0
                death_desc = "你的身体终于承受不住，永远地闭上了双眼..." if new_attrs.get("health", 0) <= 0 else "岁月不饶人，你平静地走完了这一生..."
                timeline.append({"age": next_age, "event": death_desc})

                death_cause = "疾病" if new_attrs.get("health", 0) <= 0 else "自然老死"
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

                game.attrs = new_attrs
                game.timeline = timeline
                game.is_finished = 1
                game.current_event = None
                game.ending_title = "人生落幕"
                game.phase = "dead"
                game.age = next_age
                game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                db.commit()
                return {
                    "gameId": game.game_id, "age": game.age, "phase": game.phase,
                    "log": result_log, "attrs": game.attrs, "attrChange": attr_change,
                    "timeline": game.timeline, "nextEvent": None, "isFinished": True,
                }

            if use_ai:
                ctx = GameContext(
                    age=next_age, attrs=new_attrs, talents=game.talents or [],
                    life_state=game.life_state or {}, world=game.world,
                )
                ctx._used_events = used_events

                db_event = None
                matched_event = match_events(ctx, top_n=1, event_type="choice") if random.random() < 0.4 else None
                matched_is_death = False
                if matched_event:
                    matched_tags = matched_event.get("tags", []) or []
                    matched_category = matched_event.get("category", "")
                    matched_is_death = "category:death" in matched_tags or matched_category == "死亡"

                if matched_event:
                    choices = matched_event.get("choices", [])
                    attr_changes_list = matched_event.get("attr_changes", [{}] * len(choices))
                    ai_attr_change = attr_changes_list[0] if attr_changes_list else {}
                    world_attrs = WORLD_ATTRS.get(game.world, {})
                    ai_attr_change = {k: v for k, v in ai_attr_change.items() if k in world_attrs or k == "money"}

                    t_bonus = apply_talent_bonus(decayed_talents, ai_attr_change)
                    attr_change = dict(ai_attr_change)
                    for k, v in t_bonus.items():
                        attr_change[k] = attr_change.get(k, 0) + v
                    for k, v in ai_attr_change.items():
                        _apply_attr(new_attrs, k, v)
                    for k, v in t_bonus.items():
                        if k in new_attrs:
                            _apply_attr(new_attrs, k, v)

                    event_text_for_comments = f"{matched_event.get('title', '')} {matched_event.get('content', '')[:100]}"
                    comments = generate_comments(event_text_for_comments, count=3)

                    save_diary_entry(game.game_id, next_age, f"{current_event['title']} → {matched_event.get('title', '')}"[:200])

                    choice_entry = {"age": game.age, "event": f"{current_event['title']} → {matched_event.get('title', '')}", "attrChange": attr_change}
                    insert_idx = len(timeline)
                    for i in range(len(timeline) - 1, -1, -1):
                        if timeline[i].get("age") == next_age:
                            insert_idx = i
                    timeline.insert(insert_idx, choice_entry)

                    if matched_is_death:
                        death_cause = matched_event.get("title", "意外")
                        death_desc = f"{matched_event.get('title', '')}——{matched_event.get('content', '')}" if matched_event.get('content') else "你的生命走到了尽头..."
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
                        game.is_finished = 1
                        game.current_event = None
                        game.ending_title = "人生落幕"
                        game.phase = "dead"
                        game.age = next_age
                        game.attrs = new_attrs
                        game.timeline = timeline
                        game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        db.commit()
                        result = {
                            "gameId": game.game_id, "age": game.age, "phase": game.phase,
                            "log": matched_event.get("title", ""), "attrs": game.attrs,
                            "attrChange": attr_change, "timeline": game.timeline,
                            "nextEvent": None, "isFinished": True,
                            "shouldDrawTalent": None,
                            "fortune": fortune_data,
                            "comments": comments,
                        }
                        return result

                    game.current_event = ensure_min_choices({
                        "age": next_age, "title": matched_event.get("title", ""),
                        "description": matched_event.get("content", ""),
                        "choices": choices if choices else None,
                    })
                    if game.current_event:
                        game.current_event["age"] = next_age
                    game.age = next_age
                    game.attrs = new_attrs
                    game.timeline = timeline
                    game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    db.commit()
                    used_events.add(matched_event["id"])
                    result = {
                        "gameId": game.game_id, "age": game.age, "phase": game.phase,
                        "log": matched_event.get("title", ""), "attrs": game.attrs,
                        "attrChange": attr_change, "timeline": game.timeline,
                        "nextEvent": game.current_event, "isFinished": False,
                        "shouldDrawTalent": get_should_draw(game.mid_game_draws, prev_age, game.age),
                        "fortune": fortune_data,
                        "comments": comments,
                    }
                    return result

                encounter = None
                encounter_prompt = ""

                enc_prob = calculate_encounter_probability(ctx)
                if random.random() < enc_prob:
                    current_state = game.life_state or {}
                    met_encounters = current_state.get("met_encounters", {})

                    if met_encounters and random.random() < 0.5:
                        enc_id = random.choice(list(met_encounters.keys()))
                        enc_info = met_encounters[enc_id]
                        enc_lifespan = enc_info["lifespan"]
                        enc_appear_age = enc_info["appear_age"]
                        age_diff = enc_appear_age - enc_info["first_meet_age"]
                        enc_die_at_player_age = enc_lifespan - age_diff

                        if next_age <= enc_die_at_player_age:
                            enc_game = db.query(Game).filter(Game.game_id == enc_id).first()
                            if enc_game:
                                enc_gender = enc_game.gender
                                enc_talents = "、".join(t["name"] for t in (enc_game.talents or []))
                                enc_title = enc_game.ending_title_name or ""
                                enc_nickname = enc_game.nickname or ""
                                enc_summary = (enc_game.ending_summary or "")[:150]
                                enc_name = enc_nickname or enc_title or "神秘人"

                                encounter = {
                                    "gender": enc_gender, "age": enc_lifespan, "attrs": enc_game.attrs,
                                    "talents": enc_talents, "titleName": enc_title,
                                    "nickname": enc_nickname, "summary": enc_summary, "gameId": enc_id,
                                }
                                enc_current_age = next_age + age_diff

                                encounter_prompt = ENCOUNTER_PROMPT_TEMPLATE.format(
                                    location="路上",
                                    player_a_profile=f"姓名：{enc_name}，{enc_gender}性，{enc_current_age}岁，天赋：{enc_talents}，称号：{enc_title}",
                                )
                    else:
                        encounter = get_random_encounter(db, game.world, game.game_id)
                        if encounter:
                            enc_lifespan = encounter["age"]
                            if enc_lifespan <= next_age:
                                encounter = None
                            else:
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
                                else:
                                    if "met_encounters" not in current_state:
                                        current_state["met_encounters"] = {}
                                    current_state["met_encounters"][encounter["gameId"]] = {
                                        "first_meet_age": next_age,
                                        "lifespan": enc_lifespan,
                                        "appear_age": enc_appear_age,
                                    }
                                    game.life_state = current_state

                                    encounter_prompt = ENCOUNTER_PROMPT_TEMPLATE.format(
                                        location="街上",
                                        player_a_profile=f"姓名：{enc_name}，{enc_gender}性，{enc_appear_age}岁，天赋：{enc_talents}，称号：{enc_title}，简介：{enc_summary[:100]}",
                                    )

                recent_timeline = "；".join(f"{t['age']}岁:{t['event']}" for t in (game.timeline or [])[-12:])
                attrs_str = json.dumps(new_attrs, ensure_ascii=False)
                xianxia_hint = "适当推进修炼境界。" if game.world == "xianxia" else ""

                weights = game.category_weights or {}
                pref_hint = ""
                if weights:
                    top = sorted(weights.items(), key=lambda x: x[1], reverse=True)[:3]
                    pref_hint = f"\n玩家偏好：{'、'.join(f'{k}({v}次)' for k, v in top)}。优先生成相关事件。"

                talent_tags = set()
                for t in (game.talents or []):
                    effect = t.get("effect", {})
                    for tag in effect.get("tags_add", []):
                        talent_tags.add(tag)
                talent_hint = f"\n玩家持有标签：{', '.join(talent_tags)}" if talent_tags else ""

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

                full_prompt = f"【{world_name}】{world_hint}\n你，{game.gender}性，{next_age}岁，属性{attrs_str}，天赋：{talents_str}\n最近履历：{recent_timeline}\n上事件：{current_event['title']}\n你的选择：{choice_text}{pref_hint}{talent_hint}\n\n{fortune_hint}\n{era_hint}\n\n描述选择结果(20字内)，计算属性变化(至少1项,-2到+2)，生成{next_age}岁事件(标题+描述30字内)+3选项(每项5字内)。{xianxia_hint}\n年龄超75或health<=0可触发死亡。\n{AGE_CONSTRAINTS}\n{encounter_prompt}\n\nJSON：{JSON_TEMPLATE}"

                ai_result = await call_ai(SYSTEM_PROMPT, full_prompt)
                ai_attr_change = ai_result.get("attrChange", {})
                world_attrs = WORLD_ATTRS.get(game.world, {})
                ai_attr_change = {k: v for k, v in ai_attr_change.items() if k in world_attrs or k == "money"}

                t_bonus = apply_talent_bonus(decayed_talents, ai_attr_change)
                merged_attr_change = dict(ai_attr_change)
                for k, v in t_bonus.items():
                    merged_attr_change[k] = merged_attr_change.get(k, 0) + v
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

                event_tags = current_event.get("tags", [])
                if event_tags:
                    weights = dict(game.category_weights or {})
                    for tag in event_tags:
                        weights[tag] = weights.get(tag, 0) + 1
                    game.category_weights = weights

                new_tags = ai_result.get("tags", [])
                if new_tags:
                    current_state = dict(game.life_state or {})
                    player_tags = list(current_state.get("player_tags", []))
                    for nt in new_tags:
                        if nt not in player_tags:
                            player_tags.append(nt)
                    current_state["player_tags"] = player_tags
                    game.life_state = current_state

                process_ai_result_side_effects(game.game_id, next_age, ai_result, current_event['title'], game)

                choice_entry = {"age": game.age, "event": f"{current_event['title']} → {ai_result.get('log', '')}", "attrChange": attr_change}
                insert_idx = len(timeline)
                for i in range(len(timeline) - 1, -1, -1):
                    if timeline[i].get("age") == next_age:
                        insert_idx = i
                timeline.insert(insert_idx, choice_entry)

                if ai_result.get("isDead") or new_attrs.get("health", 1) <= 0 or matched_is_death:
                    death_cause = ai_result.get("death_cause", "意外")
                    ai_log_text = ai_result.get("story") or ai_result.get("log", "")
                    if matched_is_death and matched_event:
                        matched_m_title = matched_event.get("title", "")
                        matched_m_content = matched_event.get("content", "")
                        death_desc = f"{matched_m_title}——{matched_m_content}" if matched_m_content else "你的生命走到了尽头..."
                        if not ai_log_text:
                            ai_log_text = death_desc
                        if death_cause == "意外":
                            death_cause = matched_m_title
                    elif ai_log_text:
                        death_desc = ai_log_text
                    else:
                        death_desc = "你的生命走到了尽头..."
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
                        game.current_event = ensure_min_choices(raw_next_event)
                        if game.current_event:
                            game.current_event["age"] = next_age
                        game.age = next_age

                game.attrs = new_attrs
                game.timeline = timeline
                game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                db.commit()

                result = {
                    "gameId": game.game_id, "age": game.age, "phase": game.phase,
                    "log": ai_result.get("log", ""), "attrs": game.attrs,
                    "attrChange": attr_change, "timeline": game.timeline,
                    "nextEvent": None if game.is_finished else game.current_event,
                    "isFinished": bool(game.is_finished),
                    "shouldDrawTalent": None if game.is_finished else get_should_draw(game.mid_game_draws, prev_age, game.age),
                    "fortune": fortune_data,
                    "comments": ai_result.get("_comments", []),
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
            else:
                choice_entry = {"age": game.age, "event": f"{current_event['title']} → {result_log}", "attrChange": attr_change}
                insert_idx = len(timeline)
                for i in range(len(timeline) - 1, -1, -1):
                    if timeline[i].get("age") == next_age:
                        insert_idx = i
                timeline.insert(insert_idx, choice_entry)

                game.attrs = new_attrs
                game.timeline = timeline
                game.age = next_age
                game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                db.commit()

                current_event = {"title": f"{next_age}岁", "description": "时光飞逝...", "choices": []}
                result_log = "平淡的岁月悄然流逝..."
                continue

        game.attrs = new_attrs
        game.timeline = timeline
        game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.commit()
        return {
            "gameId": game.game_id, "age": game.age, "phase": game.phase,
            "log": "平淡的岁月悄然流逝...", "attrs": game.attrs,
            "attrChange": attr_change, "timeline": game.timeline,
            "nextEvent": game.current_event, "isFinished": False,
            "shouldDrawTalent": get_should_draw(game.mid_game_draws, prev_age, game.age),
        }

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

    body = await req.json()
    game_id = body.get("gameId")

    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if not game.is_finished:
        return make_resp(400, msg="游戏尚未结束")

    if game.ending_summary:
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
    recent_timeline = "；".join(f"{t['age']}岁:{t['event']}" for t in (game.timeline or [])[-15:])

    user_prompt = FINISH_PROMPT_TEMPLATE.format(
        world_name=world_name, gender=game.gender, age=game.age,
        attrs_json=json.dumps(game.attrs, ensure_ascii=False),
        talents_str=talents_str, timeline_str=recent_timeline,
    )

    try:
        ai_result = await call_ai(SYSTEM_PROMPT, user_prompt)
        game.ending_summary = ai_result.get("summary", "")
        game.ending_title_name = ai_result.get("title_name", "")
        game.score = ai_result.get("score", 0)
        game.personality_analysis = ai_result.get("personality_analysis", "")
        game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.commit()

        death_cause = ai_result.get("death_cause", "自然老死")
        record_death_cause(death_cause)
        record_age_at_death(game.age)
        record_world_played(game.world)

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

    if game.world == "bazi":
        default_attrs = {"health": 5, "wealth": 5, "intelligence": 5, "appearance": 5, "social": 5, "happiness": 50, "money": 0}
    else:
        base = WORLD_ATTRS[game.world]
        default_attrs = {k: 0 for k in base}
        default_attrs["happiness"] = 50

    init_money = 0
    if game.world != "xianxia":
        talent_base = {"SS": 2000000, "S": 1000000, "A": 500000, "epic": 1000000, "rare": 200000, "common": 10000, "B": 200000, "C": 50000, "D": 10000}
        talent_base_negative = {"SS": 1000000, "S": 500000, "A": 250000, "epic": 500000, "rare": 100000, "common": 5000, "B": 100000, "C": 25000, "D": 5000}
        for t in (game.talents or []):
            is_negative = t.get("negative", False)
            base_map = talent_base_negative if is_negative else talent_base
            grade = t.get("grade", t.get("rarity", "C"))
            base_money = base_map.get(grade, 10000)
            wealth_points = default_attrs.get("wealth", 1)
            init_money = base_money * max(wealth_points, 1)
            break
    default_attrs["money"] = init_money

    used_events.clear()

    game.age = 0
    game.phase = "birth"
    game.is_finished = 0
    game.timeline = []
    game.background = None
    game.current_event = None
    game.ending_title = None
    game.ending_title_name = None
    game.score = None
    game.ending_summary = None
    game.personality_analysis = None
    game.attrs = default_attrs
    game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    db.commit()

    logger.info(f"重新开始游戏-世界:{game.world}")
    return make_resp(data={
        "gameId": game.game_id, "world": game.world, "gender": game.gender,
        "age": 0, "phase": "birth", "attrs": game.attrs,
        "talents": game.talents, "bazi": game.bazi, "isFinished": False,
        "nickname": game.nickname,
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
        "gameId": game.game_id, "world": game.world, "name": game.name,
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
