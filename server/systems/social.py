"""
社交评论系统
根据游戏事件的关键词自动识别事件类别，并生成对应风格的模拟评论，
模拟社交媒体上其他玩家对事件的反应。评论数据持久化到数据库。
"""

import random
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

COMMENT_TRIGGERS = {
    "rich": ["wealth_change", "暴富", "发财", "赚到", "投资成功"],
    "poor": ["wealth_change", "破产", "负债", "被骗", "亏了"],
    "love": ["love", "恋爱", "表白", "心动", "结婚", "求婚"],
    "breakup": ["love", "分手", "失恋", "被甩", "出轨"],
    "prison": ["crime", "入狱", "被抓", "犯罪"],
    "fame": ["achievement", "成名", "冠军", "第一", "获奖"],
    "illness": ["health", "住院", "生病", "手术", "癌症"],
    "death": ["death", "去世", "离世", "死亡"],
}

COMMENT_POOL = {
    "rich": ["这就去报警！", "羡慕哭了，能不能带我？", "财富自由的味道！", "钞能力觉醒！", "请问还缺朋友吗？"],
    "poor": ["天台的风好大", "打工是不可能打工的", "钱不是万能的，但没钱是万万不能的", "理财课了解一下？", "命运就是这么捉弄人"],
    "love": ["甜到我了！", "什么时候轮到我？", "这狗粮我先干为敬", "官宣！", "祝福祝福！"],
    "breakup": ["下一个更好", "时间会治愈一切", "这不科学！", "别难过，面包会有的", "渣！"],
    "prison": ["法网恢恢疏而不漏", "进去好好改造", "这下要踩缝纫机了", "律师函警告", "失去自由的味道"],
    "fame": ["大佬带带我！", "膜拜！", "人生巅峰！", "这就是传说中的天选之人吗？", "可以写自传了"],
    "illness": ["保重身体啊", "健康才是最大的财富", "早日康复！", "别硬撑，去看医生", "身体是革命的本钱"],
    "death": ["一路走好", "R.I.P.", "人生无常", "珍惜当下吧", "来世再见"],
}


def detect_event_category(event_text):
    if not event_text:
        return None
    for category, (_, *keywords) in COMMENT_TRIGGERS.items():
        for kw in keywords:
            if kw in event_text:
                return category
    return None


def generate_comments(event_text, count=3):
    category = detect_event_category(event_text)
    if not category:
        return []
    pool = COMMENT_POOL.get(category, [])
    if not pool:
        return []
    selected = random.sample(pool, min(count, len(pool)))
    return selected


def save_comments(event_id, comments):
    from database import SessionLocal
    from sqlalchemy import text
    db = SessionLocal()
    try:
        db.execute(text(
            "INSERT INTO comments (event_id, comments_data, created_at) VALUES (:eid, :data, NOW()) "
            "ON DUPLICATE KEY UPDATE comments_data=:data, created_at=NOW()"
        ), {"eid": event_id, "data": json.dumps(comments, ensure_ascii=False)})
        db.commit()
    except Exception:
        try:
            db.execute(text(
                "CREATE TABLE IF NOT EXISTS comments (id INT AUTO_INCREMENT PRIMARY KEY, "
                "event_id VARCHAR(100) UNIQUE, comments_data JSON, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)"
            ))
            db.commit()
            db.execute(text(
                "INSERT INTO comments (event_id, comments_data) VALUES (:eid, :data)"
            ), {"eid": event_id, "data": json.dumps(comments, ensure_ascii=False)})
            db.commit()
        except Exception as e:
            logger.warning(f"Failed to save comments: {e}")
    finally:
        db.close()


def get_comments(event_id):
    from database import SessionLocal
    from sqlalchemy import text
    db = SessionLocal()
    try:
        result = db.execute(text("SELECT comments_data FROM comments WHERE event_id = :eid"), {"eid": event_id}).fetchone()
        if result:
            data = result[0]
            if isinstance(data, str):
                return json.loads(data)
            return data if isinstance(data, list) else []
        return []
    except Exception:
        return []
    finally:
        db.close()
