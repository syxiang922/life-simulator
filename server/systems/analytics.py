"""
数据分析系统
用于统计玩家死亡原因、职业分布、年龄分布、世界分布等游戏数据，
以及管理玩家日记的保存、查询和精彩回顾生成。
所有数据持久化到数据库。
"""

import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


def record_death_cause(cause):
    if not cause:
        return
    from database import SessionLocal
    from models.game import Statistic
    db = SessionLocal()
    try:
        row = db.query(Statistic).filter(
            Statistic.stat_type == "death_cause",
            Statistic.stat_key == cause,
        ).first()
        if row:
            row.stat_value = (row.stat_value or 0) + 1
            row.updated_at = datetime.now()
        else:
            db.add(Statistic(stat_type="death_cause", stat_key=cause, stat_value=1))
        db.commit()
    finally:
        db.close()


def record_age_at_death(age):
    bucket = f"{(age // 10) * 10}s"
    from database import SessionLocal
    from models.game import Statistic
    db = SessionLocal()
    try:
        row = db.query(Statistic).filter(
            Statistic.stat_type == "age_dist",
            Statistic.stat_key == bucket,
        ).first()
        if row:
            row.stat_value = (row.stat_value or 0) + 1
            row.updated_at = datetime.now()
        else:
            db.add(Statistic(stat_type="age_dist", stat_key=bucket, stat_value=1))
        db.commit()
    finally:
        db.close()


def record_world_played(world):
    if not world:
        return
    from database import SessionLocal
    from models.game import Statistic
    db = SessionLocal()
    try:
        row = db.query(Statistic).filter(
            Statistic.stat_type == "world_dist",
            Statistic.stat_key == world,
        ).first()
        if row:
            row.stat_value = (row.stat_value or 0) + 1
            row.updated_at = datetime.now()
        else:
            db.add(Statistic(stat_type="world_dist", stat_key=world, stat_value=1))
        db.commit()
    finally:
        db.close()


def get_all_stats():
    from database import SessionLocal
    from models.game import Statistic
    db = SessionLocal()
    try:
        death_causes = {}
        age_distribution = {}
        world_distribution = {}
        for row in db.query(Statistic).all():
            if row.stat_type == "death_cause":
                death_causes[row.stat_key] = row.stat_value
            elif row.stat_type == "age_dist":
                age_distribution[row.stat_key] = row.stat_value
            elif row.stat_type == "world_dist":
                world_distribution[row.stat_key] = row.stat_value
        return {
            "death_causes": death_causes,
            "age_distribution": age_distribution,
            "world_distribution": world_distribution,
        }
    finally:
        db.close()


def save_diary_entry(player_id, age, entry_text):
    from database import SessionLocal
    from models.game import Diary
    db = SessionLocal()
    try:
        db.add(Diary(game_id=player_id, age=age, content=entry_text))
        db.commit()
    finally:
        db.close()
    return {"age": age, "text": entry_text, "timestamp": datetime.now().isoformat()}


def get_diary_entries(player_id, limit=100):
    from database import SessionLocal
    from models.game import Diary
    db = SessionLocal()
    try:
        rows = db.query(Diary).filter(Diary.game_id == player_id).order_by(Diary.age.desc()).limit(limit).all()
        return [{"age": r.age, "text": r.content, "timestamp": r.created_at.isoformat() if r.created_at else ""} for r in rows]
    finally:
        db.close()


def get_diary_highlights(player_id, count=5):
    entries = get_diary_entries(player_id, limit=50)
    if len(entries) <= count:
        return entries
    scored = []
    highlight_keywords = ["开心", "激动", "幸福", "成功", "第一", "结婚", "出生",
                          "后悔", "悲伤", "失去", "绝望", "痛苦", "遗憾",
                          "惊讶", "震撼", "意外", "命运", "转折"]
    for entry in entries:
        text = entry.get("text", "")
        score = sum(2 for kw in highlight_keywords if kw in text)
        scored.append((score, entry))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [entry for _, entry in scored[:count]]


def generate_deathbed_review(player_id):
    highlights = get_diary_highlights(player_id, count=5)
    if not highlights:
        return "你的一生如白驹过隙，来不及回忆便已结束。"
    lines = []
    for h in highlights:
        age = h.get("age", "?")
        text = h.get("text", "")
        lines.append(f"{age}岁那年，{text}")
    review = "你的一生在眼前闪过...\n\n"
    review += "\n".join(f"· {line}" for line in lines)
    review += "\n\n这一切，都结束了。"
    return review
