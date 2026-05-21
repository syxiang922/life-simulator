"""
事件生成脚本 - 使用AI批量生成现代都市事件
运行方式：cd server && python generate_events.py
"""

import asyncio
import json
import httpx
import random
import sys
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))
import time
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from config import settings
from models.event import Event

# 强制刷新输出
def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)

# 年龄阶段定义
AGE_STAGES = [
    # {"name": "幼儿期", "min": 0, "max": 5, "categories": ["家庭", "启蒙", "成长"]},
    {"name": "童年期", "min": 6, "max": 11, "categories": ["学业", "友谊", "兴趣", "家庭", "校园"]},
    {"name": "青春期", "min": 12, "max": 17, "categories": ["学业", "青春", "友情", "家庭", "兴趣", "网络"]},
    {"name": "青年期", "min": 18, "max": 25, "categories": ["学业", "工作", "恋爱", "社交", "成长", "兴趣"]},
    {"name": "成年期", "min": 26, "max": 35, "categories": ["工作", "恋爱", "家庭", "创业", "社交", "健康"]},
    {"name": "中年期", "min": 36, "max": 50, "categories": ["工作", "家庭", "健康", "投资", "社交", "兴趣"]},
    {"name": "中老年期", "min": 51, "max": 65, "categories": ["健康", "家庭", "工作", "兴趣", "社交"]},
    {"name": "老年期", "min": 66, "max": 80, "categories": ["健康", "家庭", "兴趣", "回忆", "社交"]},
]

# 主线定义
MAINLINES = ["学业", "工作", "恋爱", "家庭", "创业", "艺术", "冒险"]

# 稀有度
RARITIES = ["common", "common", "common", "rare", "rare", "epic"]

SYSTEM_PROMPT = """你是一个专业的人生模拟器事件生成器。请为玩家生成完全原创的人生事件。

【核心理念】
人生不是标准模板，每个人的经历都不同。要写出真实、多元、有起伏的人生，包括：
- 学业：不只是升学，也有辍学、复读、转学、厌学、偏科、留学失败等
- 友情：不只是好朋友，也有狐朋狗友、酒肉朋友、校园霸凌、背叛、孤立等
- 家庭：父母可能离婚、争吵、家暴、偏心，也可能是单亲、隔代抚养、留守儿童
- 兴趣：不只是钢琴绘画，也有电子竞技、编程、健身、滑板、街舞、说唱、追星、短视频创作等
- 恋爱：有甜蜜也有劈腿、被绿、异地恋、相亲失败、被催婚等
- 工作：有升职也有失业、被裁、996、职场PUA、创业失败等
- 健康：有强健也有抑郁、焦虑、失眠、意外受伤、慢性病等

【要求】
1. 事件必须真实、有深度，符合对应年龄段的现实生活
2. 每个事件需要3个选择，代表不同的人生态度
3. 属性变化必须与事件有明确因果关系
4. 金钱变化要合理（工作赚钱、投资收益、消费支出等）
5. 输出严格的JSON格式，不要添加任何其他文字
6. 不要总是正面事件，要有挫折、困境、灰色地带

【输出格式】
```json
{
  "title": "事件标题（8-15字）",
  "description": "事件描述（100-200字，生动具体）",
  "choices": [
    {
      "id": "a",
      "text": "选择1标题",
      "result": "选择1的结果描述（50-80字）",
      "attr_change": {"health": 0, "wealth": 0, "intelligence": 0, "family": 0, "appearance": 0},
      "money_change": 0,
      "state_change": {}
    },
    {
      "id": "b",
      "text": "选择2标题",
      "result": "选择2的结果描述",
      "attr_change": {"health": 0, "wealth": 0, "intelligence": 0, "family": 0, "appearance": 0},
      "money_change": 0,
      "state_change": {}
    },
    {
      "id": "c",
      "text": "选择3标题",
      "result": "选择3的结果描述",
      "attr_change": {"health": 0, "wealth": 0, "intelligence": 0, "family": 0, "appearance": 0},
      "money_change": 0,
      "state_change": {}
    }
  ],
  "tags": ["标签1", "标签2"],
  "requires": [],
  "excludes": []
}
```

【状态标签说明】
- requires: 事件出现的前置条件，玩家必须拥有这些状态
- excludes: 事件排除条件，玩家拥有这些状态时不会出现
- state_change: 选择后会添加/移除的状态

常用状态值：
- in_school: 在校读书
- dropped_out: 辍学
- has_job: 有工作
- unemployed: 失业
- married: 已婚
- divorced: 离异
- single: 单身
- has_children: 有孩子
- parents_divorced: 父母离异
- only_child: 独生子女
- in_relationship: 恋爱中
- retired: 退休
- disabled: 残疾
- in_debt: 负债
- rich: 富有

示例：
- 辍学事件: excludes: ["dropped_out"], state_change选择a: {"dropped_out": true, "in_school": false}
- 在校事件: requires: ["in_school"], excludes: ["dropped_out"]
- 工作事件: requires: ["has_job"]

【属性说明】
- health: 健康（-3到+3）
- wealth: 财富/家境（-3到+3）
- intelligence: 智慧（-3到+3）
- family: 家庭/人际关系（-3到+3）
- appearance: 颜值/外在形象（-3到+3）
- money: 金钱（独立变化，-1000到+1000）"""


async def call_ai(system_prompt: str, user_prompt: str) -> dict:
    """调用AI生成内容"""
    api_url = "https://maas-coding-api.cn-huabei-1.xf-yun.com/v2/chat/completions"
    api_key = "8232bd4e72fafdf8d50188eb06313509:YTMxZDgyODk1ZWZiY2Q0MjZhNmIyZjc5"
    
    body = {
        "model": "astron-code-latest",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.9,
        "max_tokens": 2000,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }

    for attempt in range(5):
        async with httpx.AsyncClient(timeout=120) as client:
            log(f"  请求AI (第{attempt+1}次)...")
            resp = await client.post(api_url, json=body, headers=headers)
            if resp.status_code == 200:
                break
            if resp.status_code == 503 or resp.status_code == 429:
                wait = (attempt + 1) * 5
                log(f"  服务繁忙({resp.status_code})，{wait}秒后重试...")
                await asyncio.sleep(wait)
                continue
            raise ValueError(f"AI接口返回错误 {resp.status_code}: {resp.text}")
    else:
        raise ValueError("AI接口持续繁忙，跳过")
    
    log(f"  AI响应OK")
    
    data = resp.json()
    content = data.get("choices", [{}])[0].get("message", {}).get("content", "")
    
    # 解析JSON
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        # 尝试提取JSON
        import re
        match = re.search(r"\{[\s\S]*\}", content)
        if match:
            return json.loads(match.group(0))
        raise ValueError(f"AI返回格式解析失败: {content[:200]}")


def build_prompt(age: int, category: str, mainline: str = None) -> str:
    """构建生成提示"""
    # 确定年龄阶段
    stage = None
    for s in AGE_STAGES:
        if s["min"] <= age <= s["max"]:
            stage = s
            break
    
    if not stage:
        stage = AGE_STAGES[-1]
    
    prompt = f"""请为{age}岁的玩家生成一个"{category}"类事件。

【年龄阶段】{stage['name']}（{stage['min']}-{stage['max']}岁）
【事件类别】{category}"""

    if mainline:
        prompt += f"\n【主线方向】{mainline}"
    
    prompt += f"""

【创作要求】
1. 事件必须是{age}岁的人在现实生活中可能遇到的真实情况
2. 选择要多样化，代表不同的人生态度
3. 属性变化要合理，有明确因果关系
4. 金钱变化要符合现实（工作赚钱、消费支出等）
5. 事件要有深度和意义，能引发玩家思考

请严格按照JSON格式输出，不要添加任何其他文字。"""

    return prompt


def parse_event_data(ai_result: dict, age: int, category: str, mainline: str = None) -> dict:
    """解析AI返回的事件数据"""
    title = ai_result.get("title", f"{age}岁的{category}事件")
    description = ai_result.get("description", f"你{age}岁了，遇到了一个{category}相关的事件。")
    choices = ai_result.get("choices", [])
    tags = ai_result.get("tags", [category])
    requires = ai_result.get("requires", [])
    excludes = ai_result.get("excludes", [])
    
    # 确保有3个选择
    while len(choices) < 3:
        choices.append({
            "id": chr(97 + len(choices)),
            "text": f"选择{len(choices) + 1}",
            "result": "你做出了选择。",
            "attr_change": {},
            "money_change": 0,
            "state_change": {}
        })
    
    # 格式化选择
    formatted_choices = []
    attr_changes = []
    money_changes = []
    state_changes = []
    
    for i, choice in enumerate(choices[:3]):
        formatted_choices.append({
            "id": choice.get("id", chr(97 + i)),
            "text": choice.get("text", f"选择{i + 1}"),
        })
        attr_changes.append(choice.get("attr_change", {}))
        money_changes.append(choice.get("money_change", 0))
        state_changes.append(choice.get("state_change", {}))
    
    return {
        "world": "modern",
        "age_min": max(0, age - 2),
        "age_max": min(80, age + 2),
        "category": category,
        "mainline": mainline,
        "title": title[:100],
        "description": description,
        "choices": formatted_choices,
        "attr_changes": attr_changes,
        "money_changes": money_changes,
        "tags": tags,
        "rarity": random.choice(RARITIES),
        "is_active": 1,
        "requires": requires,
        "excludes": excludes,
        "state_changes": state_changes,
    }


async def generate_events_for_age_category(session, age: int, category: str, mainline: str = None, count: int = 1):
    """为指定年龄和类别生成事件"""
    events = []
    for _ in range(count):
        try:
            prompt = build_prompt(age, category, mainline)
            ai_result = await call_ai(SYSTEM_PROMPT, prompt)
            event_data = parse_event_data(ai_result, age, category, mainline)
            event = Event(**event_data)
            session.add(event)
            session.commit()
            events.append(event_data)
            log(f"  [OK] {event_data['title']}")
            await asyncio.sleep(2)  # 避免限流
        except Exception as e:
            session.rollback()
            log(f"  [FAIL] {e}")
    return events


async def generate_all_events():
    """生成所有事件"""
    log("=" * 60)
    log("开始生成现代都市事件")
    log("=" * 60)
    
    from urllib.parse import quote_plus
    db_url = f"mysql+pymysql://{settings.DB_USER}:{quote_plus(settings.DB_PASS)}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}?charset=utf8mb4"
    engine = create_engine(db_url)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    all_events = []
    total_count = 0
    
    for stage in AGE_STAGES:
        log(f"\n【{stage['name']}】{stage['min']}-{stage['max']}岁")
        
        for category in stage["categories"]:
            log(f"  生成{category}类事件...")
            
            # 每个类别生成多个事件
            events = await generate_events_for_age_category(
                session,
                age=random.randint(stage["min"], stage["max"]),
                category=category,
                count=5
            )
            all_events.extend(events)
            total_count += len(events)
            log(f"  累计: {total_count} 个事件")
            
            # 为主线生成专属事件
            for mainline in MAINLINES:
                if mainline in stage["categories"]:
                    events = await generate_events_for_age_category(
                        session,
                        age=random.randint(stage["min"], stage["max"]),
                        category=category,
                        mainline=mainline,
                        count=3
                    )
                    all_events.extend(events)
                    total_count += len(events)
    
    session.close()
    log(f"\n总计生成 {len(all_events)} 个事件")
    return all_events


def save_to_database(events: list):
    """保存事件到数据库"""
    print("\n保存事件到数据库...")
    
    from urllib.parse import quote_plus
    # 创建数据库连接
    db_url = f"mysql+pymysql://{settings.DB_USER}:{quote_plus(settings.DB_PASS)}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}?charset=utf8mb4"
    engine = create_engine(db_url)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # 批量插入
        for event_data in events:
            event = Event(**event_data)
            session.add(event)
        
        session.commit()
        print(f"✓ 成功保存 {len(events)} 个事件到数据库")
    except Exception as e:
        session.rollback()
        print(f"✗ 保存失败: {e}")
        raise
    finally:
        session.close()


async def main():
    """主函数"""
    try:
        # 生成事件（每条自动入库）
        events = await generate_all_events()
        
        log("=" * 60)
        log(f"事件生成完成！共 {len(events)} 个事件")
        log("=" * 60)
        
    except Exception as e:
        log(f"错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
