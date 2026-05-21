"""
事件相关数据访问层

提供事件、天赋的数据查询功能
"""

from sqlalchemy.orm import Session
from models.game import Event, Talent


def get_all_events(db: Session, world: str):
    """获取指定世界的所有启用事件"""
    return db.query(Event).filter(
        Event.world == world,
        Event.is_active == 1
    ).all()


def get_event_by_id(db: Session, event_id: str):
    """根据事件ID获取事件"""
    return db.query(Event).filter(Event.event_id == event_id).first()


def get_events_by_age(db: Session, world: str, age: int):
    """获取指定年龄范围内的事件"""
    return db.query(Event).filter(
        Event.world == world,
        Event.age_min <= age,
        Event.age_max >= age,
        Event.is_active == 1
    ).all()


def get_all_talents(db: Session, world: str):
    """获取指定世界的所有启用天赋"""
    return db.query(Talent).filter(
        Talent.world == world,
        Talent.is_active == 1
    ).all()


def get_talents_by_age_group(db: Session, world: str, age_group: str):
    """获取指定年龄段的天赋"""
    return db.query(Talent).filter(
        Talent.world == world,
        Talent.age_group == age_group,
        Talent.is_active == 1
    ).all()


def get_talent_by_id(db: Session, talent_id: str):
    """根据天赋ID获取天赋"""
    return db.query(Talent).filter(Talent.talent_id == talent_id).first()
