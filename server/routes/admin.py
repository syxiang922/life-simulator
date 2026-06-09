import json
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from models.tag_translation import TagTranslation
from database import get_db
from models.event import Event, Talent
from models.game import Game
from cache import (
    update_event_in_redis, update_talent_in_redis,
    r_hset, r_hgetall, r_hget, r_delete, r_hdel,
)
from config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/admin", tags=["admin"])


def make_resp(code=200, data=None, msg=""):
    return {"code": code, "data": data, "msg": msg}


def _verify_token(req: Request):
    auth = req.headers.get("Authorization", "")
    token = auth.replace("Bearer ", "") if auth.startswith("Bearer ") else auth
    if token != settings.JWT_SECRET:
        return None
    return True


@router.get("/check")
async def check_token(req: Request):
    if not _verify_token(req):
        return make_resp(401, msg="token无效")
    return make_resp(data={"valid": True})


# ============ Games ============

@router.get("/games")
async def list_games(req: Request, db: Session = Depends(get_db)):
    world = req.query_params.get("world")
    game_id = req.query_params.get("gameId")
    ip = req.query_params.get("ip")
    is_finished = req.query_params.get("isFinished")
    page = int(req.query_params.get("page", "1"))
    page_size = int(req.query_params.get("pageSize", "20"))

    q = db.query(Game)
    if world:
        q = q.filter(Game.world == world)
    if game_id:
        q = q.filter(Game.game_id.like(f"%{game_id}%"))
    if ip:
        q = q.filter(Game.ip.like(f"%{ip}%"))
    if is_finished is not None and is_finished != "":
        q = q.filter(Game.is_finished == int(is_finished))

    total = q.count()
    rows = q.order_by(Game.updated_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return make_resp(data={
        "list": [{
            "id": r.id, "gameId": r.game_id, "ip": r.ip or "", "deviceId": r.device_id or "", "world": r.world,
            "nickname": r.nickname or "", "gender": r.gender,
            "age": r.age, "phase": r.phase,
            "is_finished": bool(r.is_finished),
            "score": r.score, "ending_title_name": r.ending_title_name or "", "talents": r.talents,
            "attrs": r.attrs, "created_at": str(r.created_at) if r.created_at else "",
            "updated_at": str(r.updated_at) if r.updated_at else "",
        } for r in rows],
        "total": total, "page": page, "pageSize": page_size,
    })


@router.get("/games/{game_id}")
async def get_game(game_id: str, req: Request, db: Session = Depends(get_db)):
    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    return make_resp(data={
        "id": game.id, "gameId": game.game_id, "ip": game.ip or "", "deviceId": game.device_id or "", "world": game.world,
        "nickname": game.nickname or "", "gender": game.gender,
        "age": game.age, "phase": game.phase,
        "is_finished": bool(game.is_finished),
        "score": game.score, "talents": game.talents,
        "attrs": game.attrs, "bazi": game.bazi,
        "background": game.background, "timeline": game.timeline,
        "current_event": game.current_event, "life_state": game.life_state,
        "ending_title": game.ending_title, "ending_title_name": game.ending_title_name,
        "ending_summary": game.ending_summary, "personality_analysis": game.personality_analysis,
        "updated_at": str(game.updated_at) if game.updated_at else "",
    })


@router.delete("/games/{game_id}")
async def delete_game(game_id: str, db: Session = Depends(get_db)):
    game = db.query(Game).filter(Game.game_id == game_id).first()
    if not game:
        return make_resp(404, msg="游戏不存在")
    db.delete(game)
    db.commit()
    logger.info(f"Deleted game {game_id}")
    return make_resp(msg="删除成功")


# ============ Events ============

@router.get("/events")
async def list_events(req: Request, db: Session = Depends(get_db)):
    world = req.query_params.get("world")
    category = req.query_params.get("category")
    title = req.query_params.get("title")
    age_min = req.query_params.get("ageMin")
    age_max = req.query_params.get("ageMax")
    page = int(req.query_params.get("page", "1"))
    page_size = int(req.query_params.get("pageSize", "20"))

    q = db.query(Event).filter(Event.is_active == 1)
    if world:
        q = q.filter(Event.world == world)
    if category:
        q = q.filter(Event.category == category)
    if title:
        q = q.filter(Event.title.like(f"%{title}%"))
    if age_min is not None:
        q = q.filter(Event.age_max >= int(age_min))
    if age_max is not None:
        q = q.filter(Event.age_min <= int(age_max))

    total = q.count()
    rows = q.order_by(Event.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return make_resp(data={
        "list": [{
            "id": r.id, "world": r.world, "title": r.title,
            "age_min": r.age_min, "age_max": r.age_max,
            "category": r.category, "rarity": r.rarity,
            "choices_count": len(r.choices) if r.choices else 0,
            "tags": r.tags, "requires": r.requires,
        } for r in rows],
        "total": total, "page": page, "pageSize": page_size,
    })


@router.get("/events/{event_id}")
async def get_event(event_id: int, db: Session = Depends(get_db)):
    row = db.query(Event).filter(Event.id == event_id).first()
    if not row:
        return make_resp(404, msg="事件不存在")
    return make_resp(data={
        "id": row.id, "world": row.world, "title": row.title,
        "description": row.content or row.description or "", "choices": row.choices,
        "attr_changes": row.attr_changes, "money_changes": row.money_changes,
        "state_changes": row.state_changes,
        "tags": row.tags, "rarity": row.rarity,
        "age_min": row.age_min, "age_max": row.age_max,
        "category": row.category, "mainline": row.mainline,
        "requires": row.requires, "excludes": row.excludes,
        "era": getattr(row, "era", "era:2020s"),
    })


@router.post("/events")
async def create_event(req: Request, db: Session = Depends(get_db)):
    body = await req.json()

    row = Event(
        world=body.get("world", "modern"),
        age_min=body.get("age_min", 0),
        age_max=body.get("age_max", 100),
        category=body.get("category", "general"),
        mainline=body.get("mainline"),
        title=body.get("title", ""),
        description=body.get("description", ""),
        choices=body.get("choices", []),
        attr_changes=body.get("attr_changes"),
        money_changes=body.get("money_changes"),
        tags=body.get("tags", []),
        rarity=body.get("rarity", "common"),
        requires=body.get("requires", []),
        excludes=body.get("excludes", []),
        state_changes=body.get("state_changes"),
        era=body.get("era", "era:2020s"),
        is_active=1,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    _sync_event_to_redis(row)

    logger.info(f"Created event {row.id}: {row.title}")
    return make_resp(data={"id": row.id})


@router.put("/events/{event_id}")
async def update_event(event_id: int, req: Request, db: Session = Depends(get_db)):
    body = await req.json()
    row = db.query(Event).filter(Event.id == event_id).first()
    if not row:
        return make_resp(404, msg="事件不存在")

    for field in ["world", "age_min", "age_max", "category", "mainline",
                   "title", "description", "choices", "attr_changes",
                   "money_changes", "tags", "rarity", "requires",
                   "excludes", "state_changes", "era"]:
        if field in body:
            setattr(row, field, body[field])

    db.commit()
    db.refresh(row)

    _sync_event_to_redis(row)

    logger.info(f"Updated event {row.id}: {row.title}")
    return make_resp(data={"id": row.id})


@router.delete("/events/{event_id}")
async def delete_event(event_id: int, db: Session = Depends(get_db)):
    row = db.query(Event).filter(Event.id == event_id).first()
    if not row:
        return make_resp(404, msg="事件不存在")

    row.is_active = 0
    db.commit()

    redis_key = f"events:{row.world}"
    r_hdel(redis_key, str(row.id))

    logger.info(f"Deleted event {row.id}")
    return make_resp(msg="删除成功")


def _sync_event_to_redis(row):
    redis_key = f"events:{row.world}"
    event_dict = {
        "id": str(row.id),
        "title": row.title,
        "content": row.content,
        "tags": row.tags or [],
        "type": "choice",
        "choices": row.choices or [],
        "attr_changes": row.attr_changes or [],
        "money_changes": row.money_changes or [],
        "state_changes": row.state_changes or [],
        "requires": row.requires or [],
        "excludes": row.excludes or [],
        "rarity": row.rarity or "common",
        "era": getattr(row, "era", "era:2020s"),
    }
    r_hset(redis_key, str(row.id), event_dict)


# ============ Talents ============

@router.get("/talents")
async def list_talents(req: Request, db: Session = Depends(get_db)):
    world = req.query_params.get("world")
    page = int(req.query_params.get("page", "1"))
    page_size = int(req.query_params.get("pageSize", "20"))

    q = db.query(Talent).filter(Talent.is_active == 1)
    if world:
        q = q.filter(Talent.world == world)

    total = q.count()
    rows = q.order_by(Talent.id.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return make_resp(data={
        "list": [{
            "id": r.id, "talent_id": r.talent_id, "world": r.world,
            "age_group": r.age_group, "polarity": r.polarity,
            "name": r.name, "grade": r.grade, "rarity": r.rarity,
        } for r in rows],
        "total": total, "page": page, "pageSize": page_size,
    })


@router.get("/talents/{talent_id_int}")
async def get_talent(talent_id_int: int, db: Session = Depends(get_db)):
    row = db.query(Talent).filter(Talent.id == talent_id_int).first()
    if not row:
        return make_resp(404, msg="天赋不存在")
    return make_resp(data={
        "id": row.id, "talent_id": row.talent_id, "world": row.world,
        "age_group": row.age_group, "polarity": row.polarity,
        "name": row.name, "grade": row.grade, "description": row.description,
        "effect": row.effect, "rarity": row.rarity,
        "decay_config": row.decay_config, "slot_weight": row.slot_weight,
        "is_premium": row.is_premium,
    })


@router.post("/talents")
async def create_talent(req: Request, db: Session = Depends(get_db)):
    body = await req.json()

    row = Talent(
        talent_id=body.get("talent_id", ""),
        world=body.get("world", "modern"),
        age_group=body.get("age_group", "0-6"),
        polarity=body.get("polarity", "positive"),
        name=body.get("name", ""),
        grade=body.get("grade", "C"),
        description=body.get("description", ""),
        effect=body.get("effect", {}),
        rarity=body.get("rarity", 0.1),
        decay_config=body.get("decay_config"),
        slot_weight=body.get("slot_weight", 1.0),
        is_premium=body.get("is_premium", False),
        is_active=1,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    _sync_talent_to_redis(row)

    logger.info(f"Created talent {row.talent_id}: {row.name}")
    return make_resp(data={"id": row.id})


@router.put("/talents/{talent_id_int}")
async def update_talent(talent_id_int: int, req: Request, db: Session = Depends(get_db)):
    body = await req.json()
    row = db.query(Talent).filter(Talent.id == talent_id_int).first()
    if not row:
        return make_resp(404, msg="天赋不存在")

    for field in ["talent_id", "world", "age_group", "polarity", "name",
                   "grade", "description", "effect", "rarity",
                   "decay_config", "slot_weight", "is_premium"]:
        if field in body:
            setattr(row, field, body[field])

    db.commit()
    db.refresh(row)

    _sync_talent_to_redis(row)

    logger.info(f"Updated talent {row.talent_id}: {row.name}")
    return make_resp(data={"id": row.id})


@router.delete("/talents/{talent_id_int}")
async def delete_talent(talent_id_int: int, db: Session = Depends(get_db)):
    row = db.query(Talent).filter(Talent.id == talent_id_int).first()
    if not row:
        return make_resp(404, msg="天赋不存在")

    row.is_active = 0
    db.commit()

    redis_key = f"talents:{row.world}"
    field = f"{row.age_group}:{row.polarity}:{row.talent_id}"
    r_hdel(redis_key, field)

    logger.info(f"Deleted talent {row.talent_id}")
    return make_resp(msg="删除成功")


def _sync_talent_to_redis(row):
    redis_key = f"talents:{row.world}"
    field = f"{row.age_group}:{row.polarity}:{row.talent_id}"
    talent_dict = {
        "id": row.talent_id,
        "name": row.name,
        "grade": row.grade,
        "desc": row.description or "",
        "effect": row.effect or {},
        "rarity": row.rarity or 0.1,
        "decay_config": row.decay_config,
        "slot_weight": row.slot_weight or 1.0,
        "is_premium": row.is_premium or False,
    }
    r_hset(redis_key, field, talent_dict)


# ============ AI Config ============

from models.game import AIConfig


@router.get("/ai-config")
async def get_ai_config(db: Session = Depends(get_db)):
    cfg = db.query(AIConfig).first()
    if not cfg:
        return make_resp(data=None)
    key = cfg.api_key
    masked = key[:8] + "*" * (len(key) - 12) + key[-4:] if len(key) > 12 else key
    return make_resp(data={
        "id": cfg.id, "endpoint": cfg.endpoint, "api_key": masked,
        "api_key_full": key,
        "model": cfg.model, "temperature": cfg.temperature,
        "max_tokens": cfg.max_tokens, "enable_thinking": bool(cfg.enable_thinking),
    })


@router.put("/ai-config")
async def update_ai_config(req: Request, db: Session = Depends(get_db)):
    body = await req.json()
    cfg = db.query(AIConfig).first()
    if not cfg:
        cfg = AIConfig()
        db.add(cfg)
    for field in ["endpoint", "api_key", "model", "temperature", "max_tokens", "enable_thinking"]:
        if field in body:
            val = body[field]
            if field == "api_key" and val and "*" in str(val) and "***" in str(val):
                continue
            setattr(cfg, field, val)
    db.commit()
    db.refresh(cfg)
    from config import settings
    settings.AI_ENDPOINT = cfg.endpoint
    settings.AI_API_KEY = cfg.api_key
    settings.AI_MODEL = cfg.model
    settings.AI_TEMPERATURE = cfg.temperature or 0.9
    settings.AI_MAX_TOKENS = cfg.max_tokens or 1000000
    settings.AI_ENABLE_THINKING = bool(cfg.enable_thinking)
    return make_resp(data={"msg": "保存成功"})


# ============ Tag Translations ============


@router.get("/tags")
async def list_tags(req: Request, db: Session = Depends(get_db)):
    if not _verify_token(req):
        return make_resp(401, msg="未授权")
    category = req.query_params.get("category")
    q = db.query(TagTranslation)
    if category:
        q = q.filter(TagTranslation.category == category)
    rows = q.order_by(TagTranslation.id).all()
    return make_resp(data=[{
        "id": r.id, "tagKey": r.tag_key, "zhLabel": r.zh_label, "category": r.category or "other",
    } for r in rows])


@router.post("/tags")
async def create_tag(req: Request, db: Session = Depends(get_db)):
    if not _verify_token(req):
        return make_resp(401, msg="未授权")
    body = await req.json()
    tag_key = body.get("tagKey", "").strip()
    zh_label = body.get("zhLabel", "").strip()
    category = body.get("category", "other")
    if not tag_key or not zh_label:
        return make_resp(400, msg="tagKey和zhLabel不能为空")
    existing = db.query(TagTranslation).filter(TagTranslation.tag_key == tag_key).first()
    if existing:
        existing.zh_label = zh_label
        existing.category = category
        db.commit()
        return make_resp(data={"id": existing.id, "tagKey": tag_key, "zhLabel": zh_label, "category": category})
    row = TagTranslation(tag_key=tag_key, zh_label=zh_label, category=category)
    db.add(row)
    db.commit()
    db.refresh(row)
    return make_resp(data={"id": row.id, "tagKey": tag_key, "zhLabel": zh_label, "category": category})


@router.put("/tags/{tag_id}")
async def update_tag(tag_id: int, req: Request, db: Session = Depends(get_db)):
    if not _verify_token(req):
        return make_resp(401, msg="未授权")
    row = db.query(TagTranslation).filter(TagTranslation.id == tag_id).first()
    if not row:
        return make_resp(404, msg="标签不存在")
    body = await req.json()
    for field in ["tagKey", "zhLabel", "category"]:
        if field in body:
            setattr(row, "tag_key" if field == "tagKey" else "zh_label" if field == "zhLabel" else "category", body[field])
    db.commit()
    return make_resp(data={"id": row.id, "tagKey": row.tag_key, "zhLabel": row.zh_label, "category": row.category})


@router.delete("/tags/{tag_id}")
async def delete_tag(tag_id: int, req: Request, db: Session = Depends(get_db)):
    if not _verify_token(req):
        return make_resp(401, msg="未授权")
    row = db.query(TagTranslation).filter(TagTranslation.id == tag_id).first()
    if not row:
        return make_resp(404, msg="标签不存在")
    db.delete(row)
    db.commit()
    return make_resp(msg="删除成功")
