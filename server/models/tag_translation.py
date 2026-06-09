from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from database import Base


class TagTranslation(Base):
    __tablename__ = "tag_translations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tag_key = Column(String(100), unique=True, nullable=False, index=True, comment="标签英文key")
    zh_label = Column(String(100), nullable=False, comment="中文翻译")
    category = Column(String(50), nullable=True, comment="分类: status/attr/relation/other")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())