"""
经济系统

管理玩家的积分（点数）、每日商店的刷新与购买，以及积分奖励规则。
"""
import json
import random
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

POINTS_KEY = "economy:life_points"
SHOP_KEY = "shop:daily"
SHOP_EXPIRE_SECONDS = 86400

_points_cache = {}
_shop_cache = None


def get_life_points(player_id):
    """获取玩家当前拥有的积分点数。

    Args:
        player_id: 玩家ID

    Returns:
        玩家当前积分点数值，若无记录则返回0
    """
    data = _points_cache.get(player_id)
    if data is not None:
        if isinstance(data, (int, float)):
            return data
        return data.get("points", 0)
    return 0


def add_life_points(player_id, amount):
    """增加玩家的积分点数。

    Args:
        player_id: 玩家ID
        amount: 增加的点数数量

    Returns:
        增加后的点数
    """
    current = get_life_points(player_id)
    new_val = current + amount
    _points_cache[player_id] = {
        "points": new_val,
        "updated": datetime.now().isoformat(),
    }
    return new_val


def spend_life_points(player_id, amount):
    """扣除玩家的积分点数，若余额不足则不扣除。

    Args:
        player_id: 玩家ID
        amount: 需要消耗的点数

    Returns:
        (是否成功, 剩余点数) 二元组。成功时为 (True, 剩余点数)，失败时为 (False, 当前点数)
    """
    current = get_life_points(player_id)
    if current < amount:
        return (False, current)
    new_val = current - amount
    _points_cache[player_id] = {
        "points": new_val,
        "updated": datetime.now().isoformat(),
    }
    return (True, new_val)


def get_shop_items(force_refresh=False):
    """获取每日商店的商品列表。

    Args:
        force_refresh: 是否强制刷新商店，默认为False

    Returns:
        商店数据字典，包含 items、refreshed_at、expires_at
    """
    global _shop_cache
    shop = _shop_cache
    if shop and not force_refresh:
        return shop
    return refresh_daily_shop()


def refresh_daily_shop():
    """刷新每日商店，从数据库中筛选天赋作为商品。

    高品质天赋中筛选 SS、S、A 级天赋，随机选取3个作为每日商店的商品。
    每个商品按品质定价：SS=500点、S=200点、A=100点。

    Returns:
        生成的商店数据字典，包含 items、refreshed_at、expires_at
    """
    from database import SessionLocal
    from models.event import Talent

    items = []
    worlds = ("modern", "xianxia", "bazi")

    db = SessionLocal()
    try:
        for world in worlds:
            rows = db.query(Talent).filter(
                Talent.is_active == 1,
                Talent.world == world,
            ).all()
            for row in rows:
                grade = row.grade or "C"
                if grade in ("SS", "S", "A"):
                    price = {"SS": 500, "S": 200, "A": 100}.get(grade, 100)
                    items.append({
                        "talent": {
                            "id": row.talent_id, "name": row.name, "grade": grade,
                            "desc": row.description, "effect": row.effect or {},
                            "rarity": row.rarity or 0.1,
                        },
                        "price": price,
                        "world": world,
                        "is_premium": grade == "SS",
                    })
    finally:
        db.close()

    selected = random.sample(items, min(3, len(items)))

    shop_data = {
        "items": selected,
        "refreshed_at": datetime.now().isoformat(),
        "expires_at": (datetime.now() + timedelta(hours=24)).isoformat(),
    }

    global _shop_cache
    _shop_cache = shop_data
    return shop_data


def purchase_shop_item(player_id, item_index):
    """玩家购买商店中的指定商品。

    Args:
        player_id: 玩家ID
        item_index: 商品在商店列表中的索引

    Returns:
        结果数据字典：
        - 成功时：含 success=True、talent、remaining_points
        - 失败时：含 success=False、msg（失败原因）
    """
    shop = get_shop_items()
    items = shop.get("items", [])
    if item_index < 0 or item_index >= len(items):
        return {"success": False, "msg": "无效的商品索引"}

    item = items[item_index]
    price = item.get("price", 100)
    success, remaining = spend_life_points(player_id, price)

    if not success:
        return {"success": False, "msg": f"积分余额不足，需要{price}点，当前{remaining}点"}

    return {
        "success": True,
        "talent": item["talent"],
        "remaining_points": remaining,
    }


def get_points_reward(action, data=None):
    """根据玩家行为获取对应积分点数奖励。

    Args:
        action: 行为类型，如 "finish_game"、"high_score"、"daily_login"、"share"、"achievement"
        data: 附加数据字典，用于高分成就的额外奖励计算

    Returns:
        应获得的积分点数值
    """
    rewards = {
        "finish_game": 50,
        "high_score": 30,
        "daily_login": 10,
        "share": 5,
        "achievement": 20,
    }

    base = rewards.get(action, 0)

    if action == "high_score" and data:
        score = data.get("score", 0)
        if score >= 90:
            base += 50
            return base
        if score >= 80:
            base += 30
            return base
        if score >= 70:
            base += 10

    return base
