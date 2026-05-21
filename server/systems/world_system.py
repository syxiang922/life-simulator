"""
世界系统
管理游戏中的世界年份推进。
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)

# 内存存储世界年份
_world_year = None


def init_world_year():
    """初始化世界年份，若未设置则设为当前真实年份。

    返回:
        当前世界年份（整数）
    """
    global _world_year
    if _world_year is None:
        _world_year = datetime.now().year
    return get_world_year()


def get_world_year():
    """获取当前的世界年份。

    返回:
        世界年份（整数），若未设置则返回当前真实年份
    """
    global _world_year
    if _world_year is not None:
        return _world_year
    return datetime.now().year


def generate_era_prompt_context(world_year):
    """根据世界年份生成时代背景提示文本

    Args:
        world_year: 世界年份

    Returns:
        str: 时代背景提示文本
    """
    decade = (world_year // 10) * 10
    return f"当前时代背景：{decade}年代，世界年份{world_year}年。"
