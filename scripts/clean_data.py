"""
数据库数据清洗脚本

修复以下问题：
1. 事件类别中英文混杂 → 统一为中文
2. attr_changes 中 "family" → "social"（现代世界）
3. state_changes 格式不一致 → 统一为 {"add":[], "remove":[]}
4. choices/attr_changes/money_changes/state_changes 数组长度不一致
5. 事件年龄范围不合理 → 按类别修正
6. era/trigger_weight 为 NULL → 回填默认值
7. 天赋 effect.stats_mod 属性名错误修正
8. 天赋 decay_config/slot_weight/is_premium 缺失 → 回填
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))

from database import SessionLocal
from models.event import Event, Talent
import json
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

CATEGORY_MAP = {
    "general": "日常", "education": "学业", "conflict": "冲突",
    "social": "社交", "career": "工作", "romance": "恋爱",
    "finance": "投资", "family": "家庭", "health": "健康",
    "life": "生活", "death": "死亡", "cultivation": "修炼",
    "adventure": "冒险", "fate": "命理",
}

CATEGORY_AGE_RULES = {
    "日常": (0, 80), "学业": (4, 25), "冲突": (5, 40),
    "社交": (10, 80), "工作": (18, 65), "恋爱": (14, 60),
    "投资": (18, 70), "家庭": (18, 80), "健康": (0, 80),
    "生活": (0, 80), "死亡": (0, 80), "修炼": (5, 80),
    "冒险": (10, 60), "命理": (0, 80),
}

MODERN_ATTRS = {"health", "wealth", "intelligence", "social", "appearance"}
XIANXIA_ATTRS = {"health", "strength", "intelligence", "luck"}
BAZI_ATTRS = {"health", "wealth", "intelligence", "social", "appearance"}

GRADE_SLOT_WEIGHTS = {"SS": 3.0, "S": 2.5, "A": 2.0, "B": 1.5, "C": 1.0, "D": 0.5}


def fix_categories(db):
    count = 0
    rows = db.query(Event).filter(Event.is_active == 1).all()
    for row in rows:
        old = row.category
        new = CATEGORY_MAP.get(old)
        if new:
            row.category = new
            count += 1
        elif old and any('\u4e00' <= c <= '\u9fff' for c in old):
            pass
        elif old:
            row.category = "日常"
            count += 1
    db.commit()
    logger.info(f"[类别] 修正 {count} 条")


def fix_attr_changes_keys(db):
    count = 0
    rows = db.query(Event).filter(Event.is_active == 1).all()
    for row in rows:
        if not row.attr_changes:
            continue
        changed = False
        new_ac = []
        for ac in row.attr_changes:
            if not isinstance(ac, dict):
                new_ac.append(ac)
                continue
            fixed = {}
            for k, v in ac.items():
                if row.world in ("modern", "bazi") and k == "family":
                    fixed["social"] = v
                    changed = True
                elif k == "happiness":
                    continue
                else:
                    fixed[k] = v
            new_ac.append(fixed)
        if changed:
            row.attr_changes = new_ac
            count += 1
    db.commit()
    logger.info(f"[属性键] 修正 family→social {count} 条")


def fix_attr_changes_invalid_keys(db):
    count = 0
    rows = db.query(Event).filter(Event.is_active == 1).all()
    for row in rows:
        if not row.attr_changes:
            continue
        valid = XIANXIA_ATTRS | {"money"} if row.world == "xianxia" else (MODERN_ATTRS | BAZI_ATTRS | {"money"})
        changed = False
        new_ac = []
        for ac in row.attr_changes:
            if not isinstance(ac, dict):
                new_ac.append(ac)
                continue
            cleaned = {k: v for k, v in ac.items() if k in valid}
            if len(cleaned) != len(ac):
                changed = True
            new_ac.append(cleaned)
        if changed:
            row.attr_changes = new_ac
            count += 1
    db.commit()
    logger.info(f"[无效属性键] 清理 {count} 条")


def fix_state_changes_format(db):
    count = 0
    rows = db.query(Event).filter(Event.is_active == 1).all()
    for row in rows:
        if not row.state_changes:
            continue
        changed = False
        new_sc = []
        for sc in row.state_changes:
            if sc is None:
                new_sc.append({"add": [], "remove": []})
                changed = True
            elif isinstance(sc, dict) and "add" not in sc and "remove" not in sc:
                adds = [k for k, v in sc.items() if v is True]
                removes = [k for k, v in sc.items() if v is False]
                new_sc.append({"add": adds, "remove": removes})
                changed = True
            else:
                new_sc.append(sc)
        if changed:
            row.state_changes = new_sc
            count += 1
    db.commit()
    logger.info(f"[状态格式] 修正 {count} 条")


def fix_array_lengths(db):
    count = 0
    rows = db.query(Event).filter(Event.is_active == 1).all()
    for row in rows:
        if not row.choices or not isinstance(row.choices, list):
            continue
        n = len(row.choices)

        ac = row.attr_changes or []
        if len(ac) != n:
            if not ac:
                row.attr_changes = [{}] * n
            elif len(ac) == 1:
                row.attr_changes = list(ac) * n
            else:
                row.attr_changes = (list(ac) + [{}] * n)[:n]
            count += 1

        mc = row.money_changes if row.money_changes is not None else []
        if len(mc) != n:
            if not mc:
                row.money_changes = [0] * n
            elif len(mc) == 1:
                row.money_changes = list(mc) * n
            else:
                row.money_changes = (list(mc) + [0] * n)[:n]
            count += 1

        sc = row.state_changes or []
        if len(sc) != n:
            if not sc:
                row.state_changes = [{"add": [], "remove": []}] * n
            elif len(sc) == 1:
                row.state_changes = list(sc) * n
            else:
                row.state_changes = (list(sc) + [{"add": [], "remove": []}] * n)[:n]
            count += 1
    db.commit()
    logger.info(f"[数组长度] 修正 {count} 条")


def fix_age_ranges(db):
    count = 0
    rows = db.query(Event).filter(Event.is_active == 1).all()
    for row in rows:
        if row.age_min > row.age_max:
            row.age_min, row.age_max = row.age_max, row.age_min
            count += 1
            continue

        rule = CATEGORY_AGE_RULES.get(row.category)
        if not rule:
            continue
        min_ok, max_ok = rule
        if row.age_min < min_ok and row.age_max >= min_ok:
            row.age_min = min_ok
            count += 1
        if row.age_max > max_ok and row.age_min <= max_ok:
            row.age_max = max_ok
            count += 1
        if row.age_min < min_ok and row.age_max > max_ok:
            row.age_min = min_ok
            row.age_max = max_ok
            count += 1
    db.commit()
    logger.info(f"[年龄范围] 修正 {count} 条")


def fix_null_fields(db):
    count = 0
    rows = db.query(Event).filter(Event.is_active == 1).all()
    for row in rows:
        if row.era is None:
            row.era = "era:2020s"
            count += 1
        if row.trigger_weight is None:
            row.trigger_weight = 100
            count += 1
        if row.choices is None:
            row.choices = []
            count += 1
        if row.tags is None:
            row.tags = []
            count += 1
    db.commit()
    logger.info(f"[空字段] 回填 {count} 条")


def fix_talent_effects(db):
    count = 0
    rows = db.query(Talent).filter(Talent.is_active == 1).all()
    for row in rows:
        if not row.effect or not isinstance(row.effect, dict):
            continue
        stats_mod = row.effect.get("stats_mod", {})
        if not stats_mod:
            continue

        valid = XIANXIA_ATTRS if row.world == "xianxia" else (MODERN_ATTRS | BAZI_ATTRS)
        changed = False
        new_mod = {}
        for k, v in stats_mod.items():
            if k == "family" and row.world in ("modern", "bazi"):
                new_mod["social"] = v
                changed = True
            elif k in valid:
                new_mod[k] = v
            elif k != "happiness":
                pass
            else:
                pass
        if changed or len(new_mod) != len(stats_mod):
            row.effect = {**row.effect, "stats_mod": new_mod}
            count += 1
    db.commit()
    logger.info(f"[天赋效果] 修正 {count} 条")


def fix_talent_meta(db):
    count = 0
    rows = db.query(Talent).filter(Talent.is_active == 1).all()
    for row in rows:
        if row.slot_weight is None or row.slot_weight == 0:
            row.slot_weight = GRADE_SLOT_WEIGHTS.get(row.grade, 1.0)
            count += 1
        if row.is_premium is None:
            row.is_premium = row.grade in ("SS", "S")
            count += 1
        if row.decay_config is None:
            desc = f"{row.name} {row.description or ''}".lower()
            stats = (row.effect or {}).get("stats_mod", {})
            if any(k in desc for k in ("体", "健", "力")) or any(s in stats for s in ("health", "strength")):
                row.decay_config = {"half_age": 40, "null_age": 60}
            elif any(k in desc for k in ("智", "悟", "脑")) or "intelligence" in stats:
                row.decay_config = {"half_age": 70, "null_age": 80}
            else:
                row.decay_config = {"half_age": 999, "null_age": 999}
            count += 1
    db.commit()
    logger.info(f"[天赋元数据] 回填 {count} 条")


def remove_duplicate_talents(db):
    count = 0
    seen = set()
    rows = db.query(Talent).filter(Talent.is_active == 1).order_by(Talent.id).all()
    for row in rows:
        key = (row.world, row.talent_id)
        if key in seen:
            row.is_active = 0
            count += 1
        else:
            seen.add(key)

    name_seen = {}
    for row in rows:
        if row.is_active != 1:
            continue
        nk = (row.world, row.age_group, row.polarity, row.name)
        if nk in name_seen:
            row.is_active = 0
            count += 1
        else:
            name_seen[nk] = row.id
    db.commit()
    logger.info(f"[重复天赋] 软删除 {count} 条")


def run_all():
    db = SessionLocal()
    try:
        logger.info("=== 开始数据清洗 ===")
        fix_categories(db)
        fix_attr_changes_keys(db)
        fix_attr_changes_invalid_keys(db)
        fix_state_changes_format(db)
        fix_array_lengths(db)
        fix_age_ranges(db)
        fix_null_fields(db)
        fix_talent_effects(db)
        fix_talent_meta(db)
        remove_duplicate_talents(db)
        logger.info("=== 数据清洗完成 ===")
    except Exception as e:
        logger.error(f"清洗失败: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    run_all()
