import json
import random
import logging
from redis_client import r_set, r_get, r_hset, r_hget, r_hgetall

logger = logging.getLogger(__name__)

COMMENTS_KEY = "comments"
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
    r_hset(COMMENTS_KEY, event_id, {
        "event_id": event_id,
        "comments": comments,
        "created_at": __import__("datetime").datetime.now().isoformat(),
    })


def get_comments(event_id):
    data = r_hget(COMMENTS_KEY, event_id)
    if data:
        return data.get("comments", [])
    return []
