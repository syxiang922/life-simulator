"""
数据库模型模块

定义游戏核心数据表：
- games: 游戏存档表，保存玩家当前游戏状态
- game_records: 游戏记录表，保存已完成的游戏历史
- events: 游戏事件库
- talents: 天赋池
- diaries: 玩家日记表
- relationships: NPC关系表
- statistics: 统计数据表
"""

from sqlalchemy import Column, Integer, String, Text, JSON, SmallInteger, Float, Boolean, DateTime, ForeignKey, Index
from sqlalchemy.sql import func
from database import Base


class Game(Base):
    """游戏存档表 - 保存玩家当前进行中的游戏状态"""
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(String(36), unique=True, nullable=False, index=True, comment="游戏唯一ID")
    ip = Column(String(45), nullable=True, index=True, comment="玩家IP地址")
    device_id = Column(String(64), nullable=True, index=True, comment="设备唯一标识")
    world = Column(String(20), nullable=False, comment="世界类型: modern/xianxia/bazi")
    nickname = Column(String(50), nullable=True, comment="玩家昵称")
    gender = Column(String(10), nullable=False, comment="性别: 男/女")
    
    # 角色属性
    attrs = Column(JSON, nullable=True, comment="属性字典: {health:5, wealth:3, ...}")
    talents = Column(JSON, nullable=True, comment="天赋列表: [{name, grade, effect, ...}]")
    bazi = Column(JSON, nullable=True, comment="八字数据(仅八字世界)")
    
    # 游戏进度
    age = Column(Integer, default=0, comment="当前年龄")
    phase = Column(String(30), default="birth", comment="游戏阶段: birth/playing/dead")
    is_finished = Column(SmallInteger, default=0, comment="是否结束: 0=进行中, 1=已结束")
    
    # 故事相关
    background = Column(Text, nullable=True, comment="出生背景故事")
    timeline = Column(JSON, default=[], comment="人生时间线: [{age, event, attrChange}]")
    current_event = Column(JSON, nullable=True, comment="当前待选择事件")
    
    # 生活状态标签
    life_state = Column(JSON, nullable=True, comment="生活状态: {married:true, has_child:true, ...}")
    category_weights = Column(JSON, nullable=True, comment="事件类别偏好权重")
    mid_game_draws = Column(JSON, nullable=True, comment="已抽取天赋的年龄记录")

    # 结局相关
    score = Column(Integer, nullable=True, comment="人生评分")
    ending_title = Column(String(50), nullable=True, comment="结局标题")
    ending_title_name = Column(String(100), nullable=True, comment="人生称号")
    ending_summary = Column(Text, nullable=True, comment="人生总结")
    personality_analysis = Column(Text, nullable=True, comment="性格分析")
    
    # 时间戳
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")

    __table_args__ = (
        Index("idx_games_world", "world"),
        Index("idx_games_finished", "is_finished"),
        Index("idx_games_ip_finished", "ip", "is_finished"),
        Index("idx_games_device_finished", "device_id", "is_finished"),
    )


class GameRecord(Base):
    """游戏记录表 - 保存已完成的游戏历史（归档）"""
    __tablename__ = "game_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(String(36), unique=True, nullable=False, index=True, comment="游戏唯一ID")
    world = Column(String(20), nullable=False, comment="世界类型")
    nickname = Column(String(50), nullable=True, comment="玩家昵称")
    gender = Column(String(10), nullable=False, comment="性别")
    
    # 最终属性
    final_attrs = Column(JSON, nullable=True, comment="最终属性")
    talents = Column(JSON, nullable=True, comment="天赋列表")
    
    # 游戏结果
    death_age = Column(Integer, nullable=False, comment="死亡年龄")
    death_cause = Column(String(100), nullable=True, comment="死亡原因")
    score = Column(Integer, default=0, comment="人生评分")
    
    # AI总结
    ending_title = Column(String(50), nullable=True, comment="结局标题")
    ending_title_name = Column(String(100), nullable=True, comment="人生称号")
    ending_summary = Column(Text, nullable=True, comment="人生总结")
    personality_analysis = Column(Text, nullable=True, comment="性格分析")
    
    # 时间线摘要
    timeline_summary = Column(JSON, nullable=True, comment="重要事件摘要")
    
    # 时间戳
    created_at = Column(DateTime, server_default=func.now(), comment="游戏开始时间")
    finished_at = Column(DateTime, server_default=func.now(), comment="游戏结束时间")

    __table_args__ = (
        Index("idx_records_world", "world"),
        Index("idx_records_score", "score"),
        Index("idx_records_death_age", "death_age"),
    )


class Event(Base):
    """游戏事件库 - 存储所有可能触发的事件"""
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    event_id = Column(String(50), unique=True, nullable=False, index=True, comment="事件唯一标识")
    world = Column(String(20), nullable=False, index=True, comment="所属世界")
    
    # 触发条件
    age_min = Column(Integer, nullable=False, comment="最小触发年龄")
    age_max = Column(Integer, nullable=False, comment="最大触发年龄")
    requires = Column(JSON, nullable=True, comment="前置条件: ['married', 'has_job']")
    excludes = Column(JSON, nullable=True, comment="排斥条件: ['has_child']")
    
    # 事件内容
    title = Column(String(100), nullable=False, comment="事件标题")
    content = Column(Text, nullable=True, comment="事件描述(新)")
    description = Column(Text, nullable=False, comment="事件描述(旧)")
    category = Column(String(50), nullable=True, comment="事件类别: career/family/health...")
    tags = Column(JSON, nullable=True, comment="事件标签")
    
    # 选项配置
    type = Column(String(20), default="choice", comment="事件类型: choice/ending")
    choices = Column(JSON, nullable=True, comment="选项列表")
    attr_changes = Column(JSON, nullable=True, comment="属性变化")
    money_changes = Column(JSON, nullable=True, comment="金钱变化")
    state_changes = Column(JSON, nullable=True, comment="状态变化")
    
    # 配置
    rarity = Column(String(20), default="common", comment="稀有度")
    trigger_weight = Column(Integer, default=100, comment="触发权重")
    is_active = Column(SmallInteger, default=1, comment="是否启用")
    era = Column(String(30), nullable=True, comment="时代: era:2020s")
    mainline = Column(String(50), nullable=True, comment="主线: modern/xianxia/bazi")
    cached_results = Column(JSON, nullable=True, comment="缓存各选项的AI结果: {choice_id: {story, attrChange, ...}}")

    __table_args__ = (
        Index("idx_events_world_age", "world", "age_min", "age_max"),
        Index("idx_events_category", "category"),
    )


class Talent(Base):
    """天赋池 - 存储可抽取的天赋数据"""
    __tablename__ = "talents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    talent_id = Column(String(50), unique=True, nullable=False, index=True, comment="天赋唯一标识")
    world = Column(String(20), nullable=False, index=True, comment="所属世界")
    
    # 天赋属性
    name = Column(String(50), nullable=False, comment="天赋名称")
    grade = Column(String(5), nullable=False, comment="品级: SS/S/A/B/C/D")
    description = Column(Text, nullable=True, comment="天赋描述")
    polarity = Column(String(10), nullable=False, comment="极性: positive/negative")
    
    # 年龄段
    age_group = Column(String(10), nullable=False, index=True, comment="年龄段: 0-6/6-10/10-18/18-30/30-50/50+")
    
    # 效果配置
    effect = Column(JSON, nullable=True, comment="效果: {stats_mod:{health:1}, tags_add:['tag']}")
    rarity = Column(Float, default=0.1, comment="抽取概率权重")
    decay_config = Column(JSON, nullable=True, comment="衰减配置: {half_age:40, null_age:60}")
    slot_weight = Column(Float, default=1.0, comment="槽位权重")
    
    # 状态
    is_premium = Column(Boolean, default=False, comment="是否高级天赋")
    is_active = Column(SmallInteger, default=1, comment="是否启用")

    __table_args__ = (
        Index("idx_talents_world_age", "world", "age_group"),
        Index("idx_talents_polarity", "polarity"),
    )


class Diary(Base):
    """玩家日记表 - 存储游戏过程中的日记条目"""
    __tablename__ = "diaries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(String(36), nullable=False, index=True, comment="游戏ID")
    player_id = Column(String(36), nullable=True, index=True, comment="玩家ID(预留)")
    
    # 日记内容
    age = Column(Integer, nullable=False, comment="记录年龄")
    content = Column(Text, nullable=False, comment="日记内容")
    event_title = Column(String(100), nullable=True, comment="关联事件标题")
    
    # 属性快照
    attrs_snapshot = Column(JSON, nullable=True, comment="当时属性快照")
    
    # 时间戳
    created_at = Column(DateTime, server_default=func.now(), comment="创建时间")

    __table_args__ = (
        Index("idx_diaries_game_age", "game_id", "age"),
    )


class Relationship(Base):
    """NPC关系表 - 存储玩家与NPC的关系数据"""
    __tablename__ = "relationships"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(String(36), nullable=False, index=True, comment="游戏ID")
    
    # 关系主体
    player_id = Column(String(36), nullable=False, comment="玩家ID")
    npc_id = Column(String(100), nullable=False, comment="NPC标识")
    
    # 关系数据
    intimacy = Column(Integer, default=0, comment="亲密度: -100~100")
    status = Column(String(20), default="stranger", comment="关系状态")
    
    # 历史记录
    history = Column(JSON, nullable=True, comment="互动历史")
    met_at = Column(DateTime, nullable=True, comment="初次相识时间")
    
    # 时间戳
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")

    __table_args__ = (
        Index("idx_relations_game", "game_id"),
        Index("idx_relations_player_npc", "player_id", "npc_id"),
    )


class Statistic(Base):
    """统计数据表 - 存储全局统计数据"""
    __tablename__ = "statistics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    stat_type = Column(String(50), nullable=False, index=True, comment="统计类型: death_cause/age_dist/world_dist")
    stat_key = Column(String(100), nullable=False, comment="统计键")
    stat_value = Column(Integer, default=0, comment="统计值")
    
    # 时间戳
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")

    __table_args__ = (
        Index("idx_stats_type_key", "stat_type", "stat_key", unique=True),
    )


class AIConfig(Base):
    """AI配置表 - 存储AI调用的相关配置"""
    __tablename__ = "ai_config"

    id = Column(Integer, primary_key=True, autoincrement=True)
    endpoint = Column(String(500), nullable=False, default="https://api.deepseek.com/v1/chat/completions", comment="API端点")
    api_key = Column(String(200), nullable=False, default="", comment="API密钥")
    model = Column(String(100), nullable=False, default="deepseek-chat", comment="模型名称")
    temperature = Column(Float, default=0.9, comment="温度参数")
    max_tokens = Column(Integer, default=1000000, comment="最大token数")
    enable_thinking = Column(SmallInteger, default=0, comment="是否启用深度思考")
    
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
