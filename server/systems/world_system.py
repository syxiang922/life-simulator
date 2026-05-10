import logging
from datetime import datetime
from redis_client import r_set, r_get, r_hset, r_hget, r_incr

logger = logging.getLogger(__name__)

WORLD_YEAR_KEY = "world:current_year"
WORLD_ERA_KEY = "world:current_era"

ERA_DEFINITIONS = {
    (1990, 1999): {"era": "era:1990s", "label": "改革开放时代", "events": ["下海经商潮", "国企改革", "股市兴起"]},
    (2000, 2009): {"era": "era:2000s", "label": "互联网时代", "events": ["互联网泡沫", "房地产暴涨", "QQ时代"]},
    (2010, 2019): {"era": "era:2010s", "label": "移动互联网时代", "events": ["微信崛起", "共享经济", "直播兴起"]},
    (2020, 2029): {"era": "era:2020s", "label": "后疫情时代", "events": ["疫情冲击", "AI革命", "元宇宙"]},
    (2030, 2039): {"era": "era:2030s", "label": "AI时代", "events": ["火星殖民计划", "脑机接口普及", "自动驾驶普及"]},
    (2040, 2049): {"era": "era:2040s", "label": "太空时代", "events": ["月球基地", "量子计算普及", "基因编辑普及"]},
}


def init_world_year():
    current = r_get(WORLD_YEAR_KEY)
    if current is None:
        r_set(WORLD_YEAR_KEY, datetime.now().year)
    return get_world_year()


def get_world_year():
    val = r_get(WORLD_YEAR_KEY)
    if val is not None:
        return int(val)
    return datetime.now().year


def set_world_year(year):
    r_set(WORLD_YEAR_KEY, year)
    era = get_current_era(year)
    r_set(WORLD_ERA_KEY, era.get("era", "era:2020s"))


def advance_world_year():
    year = get_world_year()
    year += 1
    set_world_year(year)
    return year


def get_current_era(year=None):
    if year is None:
        year = get_world_year()
    for (start, end), data in ERA_DEFINITIONS.items():
        if start <= year <= end:
            return data
    if year >= 2050:
        return {"era": "era:future", "label": "未来世界", "events": ["星际旅行", "虚拟现实普及"]}
    return {"era": "era:1990s", "label": "未知时代", "events": []}


def get_era_events(year=None):
    era = get_current_era(year)
    return era.get("events", [])


def get_era_tag(year=None):
    era = get_current_era(year)
    return era.get("era", "era:2020s")


def should_trigger_era_event(age, world_year):
    if age < 18:
        return False
    if age % 10 != 0:
        return False
    return True


def generate_era_prompt_context(world_year):
    era = get_current_era(world_year)
    events = era.get("events", [])
    if not events:
        return ""
    return f"\n当前时代背景：{era['label']}（{world_year}年），时代特征：{'、'.join(events[:3])}。请在事件中融入时代特征。"
