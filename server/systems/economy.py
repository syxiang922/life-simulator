import json
import random
import logging
from datetime import datetime, timedelta
from redis_client import r_set, r_get, r_hset, r_hget, r_hgetall, r_delete

logger = logging.getLogger(__name__)

POINTS_KEY = "economy:life_points"
SHOP_KEY = "shop:daily"
SHOP_EXPIRE_SECONDS = 86400


def get_life_points(player_id):
    data = r_hget(POINTS_KEY, player_id)
    if data is not None:
        return data if isinstance(data, (int, float)) else data.get("points", 0)
    return 0


def add_life_points(player_id, amount):
    current = get_life_points(player_id)
    new_val = current + amount
    r_hset(POINTS_KEY, player_id, {"points": new_val, "updated": datetime.now().isoformat()})
    return new_val


def spend_life_points(player_id, amount):
    current = get_life_points(player_id)
    if current < amount:
        return False, current
    new_val = current - amount
    r_hset(POINTS_KEY, player_id, {"points": new_val, "updated": datetime.now().isoformat()})
    return True, new_val


def get_shop_items(force_refresh=False):
    shop = r_get(SHOP_KEY)
    if shop and not force_refresh:
        return shop
    return refresh_daily_shop()


def refresh_daily_shop():
    from data.talent_data import ALL_TALENTS
    items = []
    for world, age_groups in ALL_TALENTS.items():
        for age_group, polarity_groups in age_groups.items():
            for polarity, talents in polarity_groups.items():
                for t in talents:
                    grade = t.get("grade", "C")
                    if grade in ("SS", "S", "A"):
                        price = {"SS": 500, "S": 200, "A": 100}.get(grade, 100)
                        items.append({
                            "talent": t,
                            "price": price,
                            "world": world,
                            "is_premium": grade == "SS",
                        })

    selected = random.sample(items, min(3, len(items)))
    shop_data = {
        "items": selected,
        "refreshed_at": datetime.now().isoformat(),
        "expires_at": (datetime.now() + timedelta(hours=24)).isoformat(),
    }
    r_set(SHOP_KEY, shop_data, ex=SHOP_EXPIRE_SECONDS)
    return shop_data


def purchase_shop_item(player_id, item_index):
    shop = get_shop_items()
    items = shop.get("items", [])
    if item_index < 0 or item_index >= len(items):
        return {"success": False, "msg": "无效的商品索引"}

    item = items[item_index]
    price = item.get("price", 100)
    success, remaining = spend_life_points(player_id, price)

    if not success:
        return {"success": False, "msg": f"人生点数不足，需要{price}点，当前{remaining}点"}

    return {
        "success": True,
        "talent": item["talent"],
        "remaining_points": remaining,
    }


def get_points_reward(action, data=None):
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
        elif score >= 80:
            base += 30
        elif score >= 70:
            base += 10
    return base
