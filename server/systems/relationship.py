"""
关系系统
管理玩家与NPC之间的关系，包括亲密度、关系状态（陌生人/熟人/朋友/密友/恋人/对手/敌人），
以及关系事件触发机制的检测。所有数据持久化到数据库。
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)

RELATION_STATUS = ["stranger", "acquaintance", "friend", "close_friend", "lover", "rival", "enemy"]
INTIMACY_THRESHOLDS = {
    "stranger": (-100, 0),
    "acquaintance": (0, 20),
    "friend": (20, 50),
    "close_friend": (50, 80),
    "lover": (80, 100),
    "rival": (-50, -20),
    "enemy": (-100, -50),
}


def _get_status(intimacy):
    if intimacy >= 80:
        return "lover"
    elif intimacy >= 50:
        return "close_friend"
    elif intimacy >= 20:
        return "friend"
    elif intimacy >= 0:
        return "acquaintance"
    elif intimacy >= -50:
        return "rival"
    else:
        return "enemy"


def get_relation(player_id, npc_id):
    from database import SessionLocal
    from models.game import Relationship
    db = SessionLocal()
    try:
        row = db.query(Relationship).filter(
            Relationship.player_id == player_id,
            Relationship.npc_id == npc_id,
        ).first()
        if row:
            return {"intimacy": row.intimacy, "status": row.status, "history": row.history or [], "met_at": row.met_at.isoformat() if row.met_at else None}
        return {"intimacy": 0, "status": "stranger", "history": [], "met_at": None}
    finally:
        db.close()


def update_relation(player_id, npc_id, delta, event_text=""):
    from database import SessionLocal
    from models.game import Relationship
    db = SessionLocal()
    try:
        row = db.query(Relationship).filter(
            Relationship.player_id == player_id,
            Relationship.npc_id == npc_id,
        ).first()
        if not row:
            row = Relationship(
                game_id=player_id,
                player_id=player_id,
                npc_id=npc_id,
                intimacy=0,
                status="stranger",
            )
            db.add(row)
        current = row.intimacy or 0
        new_val = max(-100, min(100, current + delta))
        row.intimacy = new_val
        row.status = _get_status(new_val)
        if event_text:
            history = row.history or []
            history.append({"delta": delta, "event": event_text[:100], "timestamp": datetime.now().isoformat()})
            row.history = history[-20:]
        if not row.met_at:
            row.met_at = datetime.now()
        db.commit()
        return {"intimacy": row.intimacy, "status": row.status, "history": row.history or [], "met_at": row.met_at.isoformat() if row.met_at else None}
    finally:
        db.close()


def get_relation_trigger(status, intimacy):
    triggers = []
    if intimacy > 80:
        triggers.extend([
            {"type": "marry", "probability": 0.3, "event": "求婚"},
            {"type": "swear_brother", "probability": 0.2, "event": "结拜"},
        ])
    elif intimacy > 50:
        triggers.extend([
            {"type": "help", "probability": 0.4, "event": "互相帮助"},
            {"type": "confide", "probability": 0.3, "event": "倾诉心事"},
        ])
    elif intimacy < -50:
        triggers.extend([
            {"type": "revenge", "probability": 0.3, "event": "复仇"},
            {"type": "betray", "probability": 0.2, "event": "陷害"},
        ])
    return triggers


def check_relation_triggers(player_id, npc_id):
    relation = get_relation(player_id, npc_id)
    status = relation.get("status", "stranger")
    intimacy = relation.get("intimacy", 0)
    triggers = get_relation_trigger(status, intimacy)
    import random
    triggered = []
    for t in triggers:
        if random.random() < t["probability"]:
            triggered.append(t)
    return triggered


def get_all_relationships(player_id):
    from database import SessionLocal
    from models.game import Relationship
    db = SessionLocal()
    try:
        rows = db.query(Relationship).filter(Relationship.player_id == player_id).all()
        return [{"npc_id": r.npc_id, "intimacy": r.intimacy, "status": r.status} for r in rows]
    finally:
        db.close()
