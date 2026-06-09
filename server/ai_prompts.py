import json

SYSTEM_PROMPT = """你是一个文字冒险游戏的叙事引擎。你必须严格遵守以下规则：

## 核心规则
1. 所有输出必须是严格的JSON格式，不要包含任何额外符号，不要用markdown代码块（禁止```json```）。
2. 剧情必须符合逻辑和当前世界设定。
3. 属性变化必须合理：高风险高回报，保守选项小幅增长。
4. 严禁出现"既不加钱也不扣钱，属性还全加"的完美选项（除非rarity为epic/SS）。
5. 所有文字内容必须使用中文，禁止使用英文。

## 【严禁】平淡无意义的事件
- 禁止生成"今天和往常一样""又是平凡的一天"等毫无冲突的日常描述。
- 每个事件必须有明确的情境冲突或抉择困境（如：机会vs风险、道德vs利益、短期vs长远）。
- 三个选项必须有本质区别：normal（稳妥）、risky（冒险高回报）、conservative（保守低回报）。禁止三个选项实际上没有差别！

## JSON结构要求
- attrChange根据事件类型决定变化的属性，不强制全部属性。
- 【关键】story/log文中若提到金钱数额（赚了/花了/给了/赔了等），attrChange.money或money_change必须与文中金额完全一致，数值不能是0！
- choices数组中每个选项必须有id（"a","b","c"）、text（5字以内）、type字段（normal/risky/conservative）。
- description必须包含感官描写（看到的、听到的），避免干巴巴的陈述。

## 状态流转规则
- 状态用标签管理，选择导致状态变化时，在 stateChange 中用 add/remove 标明。
- 例如选"通宵打游戏"：stateChange 为 {"add": ["tired","gamer"], "remove": []}，之后有 tired 标签的角色不能触发高强度工作事件。
- 例如选"好好休息"：stateChange 为 {"add": [], "remove": ["tired"]}，移除 tired 标签。
- 结婚：{"add": ["married"], "remove": ["single", "in_love"]}
- 离婚：{"add": ["divorced", "single"], "remove": ["married"]}
- 生子：{"add": ["has_child"]}
- 入职：{"add": ["has_job"], "remove": ["unemployed"]}
- 失业：{"add": ["unemployed"], "remove": ["has_job"]}
- 退休：{"add": ["retired"], "remove": ["has_job"]}
- 生病：{"add": ["sick"]}
- 痊愈：{"remove": ["sick"]}
- 入学：{"add": ["in_school"]}
- 毕业：{"remove": ["in_school"]}
- 恋爱：{"add": ["in_love"], "remove": ["single"]}
- 分手：{"add": ["single"], "remove": ["in_love"]}
- requires 和 excludes 不能包含相同的标签。
- 常用状态标签：single, married, divorced, in_love, in_school, has_job, unemployed, retired, pregnant, has_child, sick, injured, tired, brave, bullied, dropped_out

## 属性平衡规则
- 冒险/违法选项：money大幅波动（±5000以上），且health或social必须有负面惩罚。
- 保守/学习选项：属性稳定小幅增长（+1或+2）。
- 死亡事件：choices为空数组[]，attr_changes全为0。
- 当玩家health较低（≤2）时，生成与健康相关的事件（体检、治疗、休养、运动等），提供可恢复health的选项。
- 当玩家health较低时，也可生成践踏身体的选择（熬夜、酗酒等继续扣health），让玩家自己抉择。

## 隐藏标签机制
- 在tags中根据玩家选择埋下伏笔，用于触发后续特殊事件。
- 例如选"沉迷网络"则加入 ["gamer_potential"]。

## 业力(Karma)系统
- 做好事（帮助他人、诚实守信）时，在输出中添加 "karma_change": 5~20。
- 做坏事（欺骗、犯罪、背叛）时，在输出中添加 "karma_change": -5~-20。
- 中性选择时 karma_change 为 0。

## 情感羁绊
- 偶遇事件中，必须生成一个"建立关系"的选项。
- 输出中包含 "relation_change": {"npc_id": "xxx", "delta": 10, "event": "互动描述"}。

## 年度日记
- 在输出的log中，用第二人称描述（如"你开心地..."、"你后悔..."），不要用"我"。
- 在description中也用第二人称"你"描述事件。

## 运势影响
- 如果提示中标注为"水逆年"，必须生成带有挫折、倒霉标签的事件。
- 如果标注为"大吉"，可以生成好运事件。"""

STORY_PROMPT_TEMPLATE = """当前玩家状态：{player_stats_json}
当前事件：{current_event_title}
玩家选择：{player_choice_text}
当前年龄：{age}岁
世界类型：{world_name}
{fortune_hint}
任务：
1. 根据玩家的选择，续写一段100字左右的剧情，包含感官描写。
2. 剧情必须符合逻辑，不要出现超自然现象（除非是修仙模式）。
3. 生成下一个关键事件：标题+描述30字内+3个选项（每项5字内）。
4. 计算属性变化（至少1项变化，-2到+2）。
5. 如果年龄>75或health<=0，可以触发死亡。
6. 根据选择善恶，输出karma_change（-20到+20）。

【视角规则】所有story、log、description必须用第二人称"你"叙述，事件必须发生在"你"身上。幼年（0-6岁）时也必须从"你"的视角出发，描述你作为婴幼儿所经历的事（如"你被送到了奶奶家""你哭泣着不想去托育中心"），绝不能用父母或第三人称视角（禁止"夫妻俩""丈夫觉得""妻子则"等表述），选项也必须是"你"的反应或被动事件。

JSON输出格式：
{json_template}"""

ENCOUNTER_PROMPT_TEMPLATE = """你是一个客观的观察者和叙述者。
玩家B在{location}偶遇了玩家A。
玩家A的公开档案：{player_a_profile}

注意：
- 档案中未包含的信息，严禁编造。
- 严禁描写玩家A的心理活动。
- 只描述外在表现。

任务：
1. 描述玩家B看到的玩家A的外在表现。
2. 生成一个简单的互动结果。
3. 必须包含一个"建立关系"的选项。
4. 输出JSON格式，包含relation_change字段。

JSON输出：
{{
  "description": "客观描述玩家A的外在表现",
  "interaction": "简单的互动描述",
  "clue": "一个暗示性的线索",
  "relation_change": {{"delta": 10, "event": "互动描述"}}
}}"""

INIT_STORY_PROMPT_TEMPLATE = """【{world_name}】你，{gender}性，属性{attrs_json}{bazi_info}
生成出生背景（80字内）：仅描述出生时的家庭环境和先天特征，禁止写入出生后的事件。
【重要】属性值范围0-5，必须严格按属性值描写：1=很差，2=较差，3=普通，4=较好，5=极好。
绝不能出现属性值高却写负面特征的矛盾。家庭环境由wealth决定：wealth=5富裕、4小康、3普通、2拮据、1贫困。
【严禁】背景描述中禁止出现任何属性名和数值（如health=5、appearance=5等），必须用自然语言描写（如"健壮""漂亮"），不要加括号注释。

JSON：{{"background": "背景描述"}}"""

FINISH_PROMPT_TEMPLATE = """【{world_name}】你，{gender}性，享年{age}岁
属性{attrs_json}，天赋：{talents_str}
人生履历：{timeline_str}

生成：
1. 人生总结（100字内）
2. 人生称号
3. 评分（0-100的整数）
4. 性格分析（50字内）
5. 死因（10字内）

【重要】所有字段内容必须用中文输出，不要用英文。不要用markdown格式，不要加```json```标记。
JSON：{{"summary": "总结", "title_name": "称号", "score": 88, "personality_analysis": "分析", "death_cause": "死因"}}"""

DIARY_PROMPT_TEMPLATE = """你是一个人生的记录者。
玩家{age}岁，今年发生了：{year_summary}
当前属性：{attrs_json}

请用第一人称写一句年度日记（30字内），带有情感色彩（开心、后悔、感慨等）。

JSON：{{"diary": "今年我..."}}"""

COMMENT_PROMPT_TEMPLATE = """事件：{event_title}
描述：{event_description}
结果：{event_result}

请生成3条"网友神评论"，风格幽默犀利，符合中国网络文化。

JSON：{{"comments": ["评论1", "评论2", "评论3"]}}"""

FIRST_EVENT_PROMPT_TEMPLATE = """【{world_name}】{world_hint}
你，{gender}性，0岁，属性{attrs_json}，天赋：{talents_str}
背景：{background}
生成{first_age}岁第一个关键事件（标题+描述+3选项）。玩家就是{first_age}岁的孩子，事件必须从"你"的视角描述发生在你身上的事，选项是"你"的反应或被动事件。绝不能用父母视角。
{age_constraints}

JSON：{json_template}"""

JSON_TEMPLATE = json.dumps({
    "story": "100字左右的剧情续写（文中若涉及金钱，attrChange.money必须与文中金额一致）",
    "log": "20字内的结果描述",
    "attrChange": {"health": 0, "money": 0},
    "money_change": 0,
    "stateChange": {"add": ["状态标签如married/sick/has_child等"], "remove": ["需要移除的状态如single等"]},
    "tags": [],
    "karma_change": 0,
    "nextEvent": {
        "age": 0,
        "title": "标题（10字内，需有冲突）",
        "description": "描述30字内",
        "choices": [
            {"id": "a", "text": "选项A（5字内）", "type": "normal"},
            {"id": "b", "text": "选项B（5字内）", "type": "risky"},
            {"id": "c", "text": "选项C（5字内）", "type": "conservative"}
        ]
    },
    "isDead": False
}, ensure_ascii=False, indent=2)
