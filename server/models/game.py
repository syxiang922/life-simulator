from sqlalchemy import Column, Integer, String, Text, JSON, SmallInteger
from database import Base


class LifeGame(Base):
    __tablename__ = "life_games"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(String(36), unique=True, nullable=False)
    world = Column(String(20), nullable=False)
    name = Column(String(50), nullable=False)
    gender = Column(String(10), nullable=False)
    attrs = Column(JSON)
    talents = Column(JSON)
    bazi = Column(JSON)
    age = Column(Integer, default=0)
    phase = Column(String(30), default="birth")
    is_finished = Column(SmallInteger, default=0)
    timeline = Column(JSON, default=[])
    background = Column(Text)
    current_event = Column(JSON)
    ending_title = Column(String(50))
    ending_title_name = Column(String(100))
    score = Column(Integer)
    ending_summary = Column(Text)
    personality_analysis = Column(Text)
    user_id = Column(Integer, nullable=True)
    nickname = Column(String(50), nullable=True)
    life_state = Column(JSON, nullable=True)
    category_weights = Column(JSON, nullable=True)
    mid_game_draws = Column(JSON)
    mainline = Column(String(50), nullable=True)
    created_at = Column(String(30))
    updated_at = Column(String(30))
