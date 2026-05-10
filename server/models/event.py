from sqlalchemy import Column, Integer, String, Text, JSON, SmallInteger, Float, Boolean
from database import Base


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    world = Column(String(20), nullable=False, index=True)
    age_min = Column(Integer, nullable=False, index=True)
    age_max = Column(Integer, nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)
    mainline = Column(String(50), nullable=True, index=True)
    title = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    choices = Column(JSON, nullable=False)
    attr_changes = Column(JSON, nullable=True)
    money_changes = Column(JSON, nullable=True)
    tags = Column(JSON, nullable=True)
    rarity = Column(String(20), default="common")
    is_active = Column(SmallInteger, default=1)
    requires = Column(JSON, nullable=True)
    excludes = Column(JSON, nullable=True)
    state_changes = Column(JSON, nullable=True)
    era = Column(String(30), default="era:2020s")
    trigger_weight = Column(Integer, default=100)


class Mainline(Base):
    __tablename__ = "mainlines"

    id = Column(Integer, primary_key=True, autoincrement=True)
    world = Column(String(20), nullable=False, index=True)
    name = Column(String(50), nullable=False)
    description = Column(Text, nullable=False)
    icon = Column(String(10), nullable=True)
    age_min = Column(Integer, nullable=False)
    age_max = Column(Integer, nullable=False)
    tags = Column(JSON, nullable=True)
    is_active = Column(SmallInteger, default=1)


class Talent(Base):
    __tablename__ = "talents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    talent_id = Column(String(50), unique=True, nullable=False)
    world = Column(String(20), nullable=False, index=True)
    age_group = Column(String(10), nullable=False, index=True)
    polarity = Column(String(10), nullable=False, index=True)
    name = Column(String(50), nullable=False)
    grade = Column(String(5), nullable=False)
    description = Column(Text, nullable=True)
    effect = Column(JSON, nullable=True)
    rarity = Column(Float, default=0.1)
    decay_config = Column(JSON, nullable=True)
    slot_weight = Column(Float, default=1.0)
    is_premium = Column(Boolean, default=False)
    is_active = Column(SmallInteger, default=1)
