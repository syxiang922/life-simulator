import uuid
import json
import random
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from database import get_db
from models.game import LifeGame
from services.game_service import (
    draw_talents, refresh_single, TALENT_EVENTS, WORLD_NAMES, WORLD_ATTRS,
    WORLD_TOTAL_POINTS, SYSTEM_PROMPT, AGE_CONSTRAINTS, MID_GAME_DRAW_AGES,
    MAINLINE_SWITCH_AGES, DEFAULT_MAINLINES,
    used_events, apply_talent_bonus, ensure_min_choices, get_next_age,
    is_key_event, get_should_draw, get_talent_event, get_plain_event,
    get_world_hint, call_ai, call_ai_stream, generate_year_events,
)
from log_service import send_log

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/life", tags=["life"])


def make_resp(code=200, data=None, msg=""):
    return {"code": code, "data": data, "msg": msg}


@router.post("/draw-talents")
async def draw_talents_endpoint(req: Request):
    body = await req.json()
    world = body.get("world")
    if world not in ("modern", "xianxia", "bazi"):
        return make_resp(400, msg="无效世界类型")
    result = draw_talents(world)
    logger.info(f"抽取天赋-世界:{world}, 稀有度:{result['rarity']}")
    return make_resp(data=result)


@router.post("/refresh-talent")
async def refresh_talent_endpoint(req: Request):
    body = await req.json()
    world = body.get("world")
    rarity = body.get("rarity")
    exclude_names = body.get("excludeNames", [])
    is_negative = body.get("isNegative", False)

    if world not in ("modern", "xianxia", "bazi"):
        return make_resp(400, msg="无效世界类型")
    if rarity not in ("common", "rare", "epic"):
        return make_resp(400, msg="无效稀有度")

    card = refresh_single(world, rarity, exclude_names, is_negative)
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

    game = db.query(LifeGame).filter(LifeGame.game_id == game_id).first()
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

    result = draw_talents(game.world)
    mid_game_draws[age_key] = {"rarity": result["rarity"], "drawn": True, "selected": None, "negative": bool(result.get("negative"))}
    game.mid_game_draws = mid_game_draws
    db.commit()

    logger.info(f"游戏中抽卡-{age}岁, 稀有度:{result['rarity']}")
    return make_resp(data={"age": age, "rarity": result["rarity"], "cards": result["cards"], "negative": bool(result.get("negative"))})


@router.post("/mid-game-select")
async def mid_game_select_endpoint(req: Request, db: Session = Depends(get_db)):
    body = await req.json()
    game_id = body.get("gameId")
    age = body.get("age")
    talent = body.get("talent")

    if age not in MID_GAME_DRAW_AGES:
        return make_resp(400, msg="无效年龄")

    game = db.query(LifeGame).filter(LifeGame.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if game.is_finished:
        return make_resp(400, msg="游戏已结束")

    mid_game_draws = game.mid_game_draws or {}
    if isinstance(mid_game_draws, str):
        mid_game_draws = json.loads(mid_game_draws)

    age_key = str(age)
    if not mid_game_draws.get(age_key) or not mid_game_draws[age_key].get("drawn"):
        return make_resp(400, msg=f"尚未抽取{age}岁的天赋")
    if mid_game_draws[age_key].get("selected"):
        return make_resp(400, msg=f"{age}岁的天赋已选择", data=mid_game_draws[age_key]["selected"])

    mid_game_draws[age_key]["selected"] = talent
    current_talents = game.talents or []
    current_talents.append(talent)
    game.mid_game_draws = mid_game_draws
    game.talents = current_talents
    db.commit()

    logger.info(f"游戏中选择天赋-{age}岁: {talent['name']}")
    return make_resp(data={"talents": game.talents})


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
        for key in default_attrs:
            if attrs.get(key, 0) < 0:
                return make_resp(400, msg=f"{key}不能小于0")

    game_id = str(uuid.uuid4())
    default_attrs = {"health": 5, "wealth": 5, "intelligence": 5, "family": 5, "appearance": 5} if world == "bazi" else {**attrs}

    # 计算初始金钱
    init_money = 0
    if world != "xianxia":
        talent_base = {"epic": 1000000, "rare": 200000, "common": 10000}
        talent_base_negative = {"epic": 500000, "rare": 100000, "common": 5000}
        for t in (talents or []):
            is_negative = t.get("negative", False)
            base_map = talent_base_negative if is_negative else talent_base
            base = base_map.get(t.get("rarity", "common"), 10000)
            wealth_points = default_attrs.get("wealth", 1)
            init_money = base * max(wealth_points, 1)
            break  # 只取第一个天赋

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    game = LifeGame(
        game_id=game_id, world=world, name="你", gender=gender,
        attrs={**default_attrs, "happiness": 50, "money": init_money}, talents=talents or [],
        bazi=bazi if world == "bazi" else None,
        age=0, phase="birth", is_finished=0, timeline=[],
        current_event=None, user_id=None, nickname=nickname or "",
        life_state={"in_school": True, "single": True},
        category_weights={},
        created_at=now, updated_at=now,
    )
    db.add(game)
    db.commit()
    db.refresh(game)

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

    is_stream = req.query_params.get("stream") == "1"
    body = await req.json()
    game_id = body.get("gameId")

    game = db.query(LifeGame).filter(LifeGame.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if game.is_finished:
        return make_resp(400, msg="游戏已结束")
    if game.background:
        return make_resp(400, msg="故事已初始化")

    world_name = WORLD_NAMES[game.world]
    talents_str = "、".join(f"{t['name']}({t['rarity']})" for t in (game.talents or []))

    bazi_info = ""
    if game.world == "bazi" and game.bazi:
        b = game.bazi
        bazi_info = f"\n八字：{b.get('yearGan','')}{b.get('yearZhi','')}年 {b.get('monthGan','')}{b.get('monthZhi','')}月 {b.get('dayGan','')}{b.get('dayZhi','')}日 {b.get('hourGan','')}{b.get('hourZhi','')}时"

    user_prompt = f"【{world_name}】你，{game.gender}性，属性{json.dumps(game.attrs, ensure_ascii=False)}，天赋：{talents_str}{bazi_info}\n\n生成出生背景(80字内)：仅描述出生时的家庭环境和父母情况，禁止写入出生后的事件。天赋影响仅体现在出生时的先天特征(如体弱、外貌等)，不得包含成长后的表现。\n\nJSON：{{\"background\":\"背景\"}}"

    if not is_stream:
        try:
            ai_result = await call_ai(SYSTEM_PROMPT, user_prompt)
            game.background = ai_result.get("background", "")
            game.timeline = [{"age": 0, "event": f"出生：{game.background[:80]}..."}]
            game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.commit()
            logger.info(f"初始化故事-世界:{game.world}")
            return make_resp(data={"background": game.background})
        except Exception as e:
            return make_resp(500, msg=str(e))

    async def stream_generator():
        chunks_collected = []
        try:
            ai_result = await call_ai_stream(SYSTEM_PROMPT, user_prompt, on_chunk=lambda c: chunks_collected.append(c) or _send_chunk(c))
            game.background = ai_result.get("background", "")
            game.timeline = [{"age": 0, "event": f"出生：{game.background[:80]}..."}]
            game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.commit()
            result_data = json.dumps({"background": game.background}, ensure_ascii=False)
            yield f"event: result\ndata: {result_data}\n\n"
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'msg': str(e)}, ensure_ascii=False)}\n\n"

    async def _send_chunk(c):
        pass

    collected_chunks = []

    async def stream_with_chunks():
        try:
            ai_result = await call_ai_stream(
                SYSTEM_PROMPT, user_prompt,
                on_chunk=lambda c: collected_chunks.append(c),
            )
            game.background = ai_result.get("background", "")
            game.timeline = [{"age": 0, "event": f"出生：{game.background[:80]}..."}]
            game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.commit()
            result_data = json.dumps({"background": game.background}, ensure_ascii=False)
            yield f"event: result\ndata: {result_data}\n\n"
        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'msg': str(e)}, ensure_ascii=False)}\n\n"

    async def full_stream():
        chunk_sent = []
        try:
            def send_chunk(c):
                chunk_sent.append(c)

            ai_result = await call_ai_stream(SYSTEM_PROMPT, user_prompt, on_chunk=send_chunk)

            for c in chunk_sent:
                yield f"event: chunk\ndata: {json.dumps({'text': c}, ensure_ascii=False)}\n\n"

            game.background = ai_result.get("background", "")
            game.timeline = [{"age": 0, "event": f"出生：{game.background[:80]}..."}]
            game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.commit()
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

    is_stream = req.query_params.get("stream") == "1"
    body = await req.json()
    game_id = body.get("gameId")
    choice_id = body.get("choiceId")
    custom_choice = body.get("customChoice")

    game = db.query(LifeGame).filter(LifeGame.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if game.is_finished:
        return make_resp(400, msg="游戏已结束")

    world_name = WORLD_NAMES[game.world]
    world_hint = get_world_hint(game.world)
    talents_str = "、".join(f"{t['name']}({t['rarity']})" for t in (game.talents or []))
    prev_age = game.age

    def get_random_encounter(db_session, world, exclude_id):
        import random as _rand
        q = db_session.query(LifeGame).filter(
            LifeGame.is_finished == 1, LifeGame.score > 0, LifeGame.game_id != exclude_id
        )
        if world in ("modern", "xianxia", "bazi"):
            q = q.filter(LifeGame.world == world)
        cnt = q.count()
        if cnt == 0:
            return None
        g = q.offset(_rand.randint(0, cnt - 1)).limit(1).first()
        talents_str = "、".join(t["name"] for t in (g.talents or []))
        summary = (g.ending_summary or "")[:60]
        return {
            "gender": g.gender, "age": g.age, "attrs": g.attrs,
            "talents": talents_str, "titleName": g.ending_title_name or "",
            "summary": summary, "gameId": g.game_id,
        }

    async def do_choose_logic():
        nonlocal game

        if not game.current_event:
            first_age = 4 if game.world == "xianxia" else 3
            attrs_str = json.dumps(game.attrs, ensure_ascii=False)
            bg_str = game.background or "普通家庭"
            json_template = json.dumps({"log": f"时光飞逝,你{first_age}岁了", "attrChange": {}, "isDead": False, "nextEvent": {"age": first_age, "title": "标题", "description": "描述", "choices": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}, {"id": "c", "text": "C"}]}}, ensure_ascii=False)
            prompt_lines = [
                f"【{world_name}】{world_hint}",
                f"你，{game.gender}性，0岁，属性{attrs_str}，天赋：{talents_str}",
                f"背景：{bg_str}",
                "",
                f"生成{first_age}岁第一个关键事件(标题+描述+3选项)。玩家就是{first_age}岁的孩子，事件必须从\u201c你\u201d的视角描述发生在你身上的事，选项是\u201c你\u201d的反应或被动事件。绝不能用父母视角。",
                AGE_CONSTRAINTS.format(age=first_age),
                "",
                f"JSON：{json_template}",
            ]
            user_prompt = "\n".join(prompt_lines)

            ai_result = await call_ai(SYSTEM_PROMPT, user_prompt)
            attr_change = ai_result.get("attrChange", {})
            new_attrs = dict(game.attrs) if game.attrs else {}
            t_bonus = apply_talent_bonus(game.talents, attr_change)
            merged = dict(attr_change)
            for k, v in t_bonus.items():
                merged[k] = merged.get(k, 0) + v
            for k, v in merged.items():
                if k in new_attrs:
                    new_attrs[k] = max(0, min(5, (new_attrs.get(k, 0) + v)))

            timeline = list(game.timeline or [])
            for a in range(1, first_age):
                year_events = generate_year_events(game.talents, game.world, a, game.life_state)
                for evt in year_events:
                    evt_attr = evt.get("attr", {})
                    for k, v in evt_attr.items():
                        if k in new_attrs:
                            new_attrs[k] = max(0, min(5, (new_attrs.get(k, 0) + v)))
                    timeline.append({"age": a, "event": evt["text"], "attrChange": evt_attr})
            timeline.append({"age": first_age, "event": ai_result.get("log", ""), "attrChange": merged})

            game.attrs = new_attrs
            game.timeline = timeline
            game.age = first_age
            game.current_event = ensure_min_choices(ai_result.get("nextEvent"))
            game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            db.commit()

            return {
                "gameId": game.game_id, "age": game.age, "phase": game.phase,
                "log": ai_result.get("log", ""), "attrs": game.attrs,
                "attrChange": attr_change, "timeline": game.timeline,
                "nextEvent": game.current_event, "isFinished": False,
                "shouldDrawTalent": get_should_draw(game.mid_game_draws, 0, game.age),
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
        result_log = f'你选择了"{choice_text}"。'
        attr_change = {}
        loop_count = 0

        while loop_count < 10:
            loop_count += 1
            next_age = get_next_age(game.age)

            if next_age > 80 or (next_age > 75 and random.random() < 0.3) or new_attrs.get("health", 1) <= 0:
                death_desc = "你的身体终于承受不住，永远地闭上了双眼..." if new_attrs.get("health", 0) <= 0 else "岁月不饶人，你平静地走完了这一生..."
                timeline.append({"age": game.age, "event": f"{current_event['title']}：{result_log}", "attrChange": attr_change})
                timeline.append({"age": game.age, "event": death_desc})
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

            use_ai = is_key_event(game.age, next_age)

            # 为当前年龄生成普通事件（每年4个）
            for evt in generate_year_events(game.talents, game.world, next_age, game.life_state):
                evt_attr = evt.get("attr", {})
                for k, v in evt_attr.items():
                    if k in new_attrs:
                        new_attrs[k] = max(0, min(5, (new_attrs.get(k, 0) + v)))

            if use_ai:
                encounter = None
                encounter_prompt = ""

                if random.random() < 0.3:
                    encounter = get_random_encounter(db, game.world, game.game_id)
                    if encounter:
                        enc_gender = encounter["gender"]
                        enc_talents = encounter["talents"]
                        enc_title = encounter["titleName"]
                        enc_summary = encounter["summary"]
                        encounter_prompt = (
                            f"\n\n【互动角色】你在人生中遇到了一个特别的人："
                            f"一位{enc_gender}性，天赋：{enc_talents}，"
                            f"人称\"{enc_title}\"，人生经历：{enc_summary}。"
                            f"请将此人自然地编织进事件中（如同事、对手、偶遇者等），"
                            f"并在log中提及此人。"
                        )

                recent_timeline = "；".join(f"{t['age']}岁:{t['event']}" for t in (game.timeline or [])[-12:])
                attrs_str = json.dumps(new_attrs, ensure_ascii=False)
                xianxia_hint = "适当推进修炼境界。" if game.world == "xianxia" else ""

                weights = game.category_weights or {}
                pref_hint = ""
                if weights:
                    top = sorted(weights.items(), key=lambda x: x[1], reverse=True)[:3]
                    pref_hint = f"\n玩家偏好：{'、'.join(f'{k}({v}次)' for k, v in top)}。优先生成相关事件。"

                json_template = json.dumps({"log": "结果", "attrChange": {"health": 0}, "isDead": False, "nextEvent": {"age": next_age, "title": "标题", "description": "描述", "choices": [{"id": "a", "text": "A"}, {"id": "b", "text": "B"}, {"id": "c", "text": "C"}]}}, ensure_ascii=False)
                prompt_lines = [
                    f"【{world_name}】{world_hint}",
                    f"你，{game.gender}性，{next_age}岁，属性{attrs_str}，天赋：{talents_str}",
                    f"最近履历：{recent_timeline}",
                    f"上事件：{current_event['title']}",
                    f"你的选择：{choice_text}",
                    pref_hint,
                    "",
                    f"描述选择结果(20字内)，计算属性变化(至少1项,-2到+2)，生成{next_age}岁事件(标题+描述30字内)+3选项(每项5字内)。{xianxia_hint}",
                    "年龄超75或health<=0可触发死亡。",
                    AGE_CONSTRAINTS.format(age=next_age),
                    encounter_prompt,
                    "",
                    f"JSON：{json_template}",
                ]
                user_prompt = "\n".join(prompt_lines)

                ai_result = await call_ai(SYSTEM_PROMPT, user_prompt)
                ai_attr_change = ai_result.get("attrChange", {})
                t_bonus = apply_talent_bonus(game.talents, ai_attr_change)
                merged_attr_change = dict(ai_attr_change)
                for k, v in t_bonus.items():
                    merged_attr_change[k] = merged_attr_change.get(k, 0) + v
                for k, v in ai_attr_change.items():
                    if k in new_attrs:
                        new_attrs[k] = max(0, min(5, (new_attrs.get(k, 0) + v)))
                        attr_change[k] = v
                for k, v in t_bonus.items():
                    if k in new_attrs:
                        new_attrs[k] = max(0, min(5, (new_attrs.get(k, 0) + v)))
                        attr_change[k] = attr_change.get(k, 0) + v

                state_change = ai_result.get("stateChange", {})
                if state_change:
                    current_state = dict(game.life_state or {})
                    current_state.update(state_change)
                    game.life_state = current_state

                event_tags = current_event.get("tags", [])
                if event_tags:
                    weights = dict(game.category_weights or {})
                    for tag in event_tags:
                        weights[tag] = weights.get(tag, 0) + 1
                    game.category_weights = weights

                timeline.append({"age": game.age, "event": f"{current_event['title']} → {ai_result.get('log', '')}", "attrChange": attr_change})

                # 将今年的普通事件添加到时间线
                for evt in generate_year_events(game.talents, game.world, next_age, game.life_state):
                    evt_attr = evt.get("attr", {})
                    for k, v in evt_attr.items():
                        if k in new_attrs:
                            new_attrs[k] = max(0, min(5, (new_attrs.get(k, 0) + v)))
                    timeline.append({"age": next_age, "event": evt["text"], "attrChange": evt_attr})

                if ai_result.get("isDead") or new_attrs.get("health", 1) <= 0:
                    timeline.append({"age": next_age, "event": "你的生命走到了尽头..."})
                    game.is_finished = 1
                    game.current_event = None
                    game.ending_title = "人生落幕"
                    game.phase = "dead"
                    game.age = next_age
                else:
                    game.current_event = ensure_min_choices(ai_result.get("nextEvent"))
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
                }
                if encounter:
                    result["encounter"] = {
                        "titleName": encounter["titleName"],
                        "talents": encounter["talents"],
                        "summary": encounter["summary"],
                    }
                return result
            else:
                # 非关键事件年：添加普通事件到时间线，推进1年，继续循环
                timeline.append({"age": game.age, "event": f"{current_event['title']} → {result_log}", "attrChange": attr_change})
                for evt in generate_year_events(game.talents, game.world, next_age, game.life_state):
                    evt_attr = evt.get("attr", {})
                    for k, v in evt_attr.items():
                        if k in new_attrs:
                            new_attrs[k] = max(0, min(5, (new_attrs.get(k, 0) + v)))
                            attr_change[k] = attr_change.get(k, 0) + v
                    timeline.append({"age": next_age, "event": evt["text"], "attrChange": evt_attr})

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
            return make_resp(500, msg=str(e))

    import random as _random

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
    body = await req.json()
    game_id = body.get("gameId")

    game = db.query(LifeGame).filter(LifeGame.game_id == game_id).first()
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
    talents_str = "、".join(f"{t['name']}({t['rarity']})" for t in (game.talents or []))
    recent_timeline = "；".join(f"{t['age']}岁:{t['event']}" for t in (game.timeline or [])[-15:])

    user_prompt = f"【{world_name}】你，{game.gender}性，享年{game.age}岁\n属性{json.dumps(game.attrs, ensure_ascii=False)}，天赋：{talents_str}\n人生履历：{recent_timeline}\n\n生成：1.人生总结(100字内)2.人生称号3.评分(0-100)4.性格分析(50字内)\n\nJSON：{{\"summary\":\"总结\",\"title_name\":\"称号\",\"score\":88,\"personality_analysis\":\"分析\"}}"

    try:
        ai_result = await call_ai(SYSTEM_PROMPT, user_prompt)
        game.ending_summary = ai_result.get("summary", "")
        game.ending_title_name = ai_result.get("title_name", "")
        game.score = ai_result.get("score", 0)
        game.personality_analysis = ai_result.get("personality_analysis", "")
        game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db.commit()
        logger.info(f"游戏结束-享年{game.age}岁, 评分:{game.score}")
        await send_log(f"游戏结束: {game.nickname or '匿名'} 享年{game.age}岁 评分{game.score}", "info", {"gameId": game.game_id, "age": game.age, "score": game.score, "nickname": game.nickname})

        return make_resp(data={
            "ending": {
                "title": game.ending_title, "cause": f"享年{game.age}岁",
                "score": game.score, "summary": game.ending_summary,
                "title_name": game.ending_title_name,
                "personality_analysis": game.personality_analysis,
            },
            "finalAttrs": game.attrs, "timeline": game.timeline,
        })
    except Exception as e:
        return make_resp(500, msg=str(e))


@router.post("/restart")
async def restart_endpoint(req: Request, db: Session = Depends(get_db)):
    body = await req.json()
    game_id = body.get("gameId")

    game = db.query(LifeGame).filter(LifeGame.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")

    if game.world == "bazi":
        default_attrs = {"health": 5, "wealth": 5, "intelligence": 5, "appearance": 5, "social": 5, "happiness": 50, "money": 0}
    else:
        base = WORLD_ATTRS[game.world]
        default_attrs = {k: 0 for k in base}
        default_attrs["happiness"] = 50

    # 计算初始金钱
    init_money = 0
    if game.world != "xianxia":
        talent_base = {"epic": 1000000, "rare": 200000, "common": 10000}
        talent_base_negative = {"epic": 500000, "rare": 100000, "common": 5000}
        for t in (game.talents or []):
            is_negative = t.get("negative", False)
            base_map = talent_base_negative if is_negative else talent_base
            base_money = base_map.get(t.get("rarity", "common"), 10000)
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
    query = db.query(LifeGame).order_by(LifeGame.created_at.desc())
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
    game = db.query(LifeGame).filter(LifeGame.game_id == game_id).first()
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
        "nickname": game.nickname or "",
        "createdAt": game.created_at,
    })


@router.delete("/history/{game_id}")
async def delete_history_endpoint(game_id: str, db: Session = Depends(get_db)):
    game = db.query(LifeGame).filter(LifeGame.game_id == game_id).first()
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


@router.post("/select-mainline")
async def select_mainline_endpoint(req: Request, db: Session = Depends(get_db)):
    body = await req.json()
    game_id = body.get("gameId")
    mainline = body.get("mainline")
    
    game = db.query(LifeGame).filter(LifeGame.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    if game.is_finished:
        return make_resp(400, msg="游戏已结束")
    
    game.mainline = mainline
    game.updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    db.commit()
    
    logger.info(f"选择主线-游戏:{game_id}, 主线:{mainline}")
    return make_resp(data={"mainline": mainline})


@router.get("/mainline-switch-ages")
async def get_mainline_switch_ages_endpoint():
    return make_resp(data={"switchAges": MAINLINE_SWITCH_AGES})


@router.get("/leaderboard")
async def leaderboard_endpoint(req: Request, db: Session = Depends(get_db)):
    world = req.query_params.get("world", "")
    sort_by = req.query_params.get("sort", "score")
    limit = min(int(req.query_params.get("limit", "50")), 100)

    query = db.query(LifeGame).filter(LifeGame.is_finished == 1)
    if world in ("modern", "xianxia", "bazi"):
        query = query.filter(LifeGame.world == world)

    sort_map = {
        "score": LifeGame.score.desc(),
        "age": LifeGame.age.desc(),
        "health": LifeGame.attrs["health"].desc(),
        "wealth": LifeGame.attrs["wealth"].desc(),
        "intelligence": LifeGame.attrs["intelligence"].desc(),
    }
    order = sort_map.get(sort_by, LifeGame.score.desc())
    rows = query.order_by(order).limit(limit).all()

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

    query = db.query(LifeGame).filter(LifeGame.is_finished == 1, LifeGame.score > 0)
    if world in ("modern", "xianxia", "bazi"):
        query = query.filter(LifeGame.world == world)
    if exclude_id:
        query = query.filter(LifeGame.game_id != exclude_id)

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
