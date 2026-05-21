# 数据库表结构文档

## 数据库信息
- 数据库名: `life_simulator`
- 字符集: `utf8mb4`

---

## 1. games - 游戏存档表

保存玩家当前进行中的游戏状态。

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INT | 主键，自增 |
| game_id | VARCHAR(36) | 游戏唯一ID，UUID格式 |
| world | VARCHAR(20) | 世界类型: modern/xianxia/bazi |
| nickname | VARCHAR(50) | 玩家昵称 |
| gender | VARCHAR(10) | 性别: 男/女 |
| attrs | JSON | 属性字典，如 {"health":5, "wealth":3, "intelligence":4, "social":2, "appearance":1} |
| talents | JSON | 天赋列表，如 [{"name":"神童", "grade":"S", "effect":{...}}] |
| bazi | JSON | 八字数据（仅八字世界使用） |
| age | INT | 当前年龄，默认0 |
| phase | VARCHAR(30) | 游戏阶段: birth/playing/dead |
| is_finished | TINYINT | 是否结束: 0=进行中, 1=已结束 |
| background | TEXT | 出生背景故事（AI生成） |
| timeline | JSON | 人生时间线，如 [{"age":5, "event":"上幼儿园", "attrChange":{"intelligence":1}}] |
| current_event | JSON | 当前待选择事件 |
| life_state | JSON | 生活状态标签，如 {"married":true, "has_child":true, "in_school":true} |
| category_weights | JSON | 事件类别偏好权重，如 {"career":5, "family":3} |
| mid_game_draws | JSON | 已抽取天赋的年龄记录，如 {"18":true, "28":true} |
| created_at | DATETIME | 创建时间，自动记录 |
| updated_at | DATETIME | 更新时间，自动更新 |

---

## 2. game_records - 游戏记录表

保存已完成的游戏历史（归档数据）。

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INT | 主键，自增 |
| game_id | VARCHAR(36) | 游戏唯一ID |
| world | VARCHAR(20) | 世界类型 |
| nickname | VARCHAR(50) | 玩家昵称 |
| gender | VARCHAR(10) | 性别 |
| final_attrs | JSON | 最终属性快照 |
| talents | JSON | 天赋列表 |
| death_age | INT | 死亡年龄 |
| death_cause | VARCHAR(100) | 死亡原因，如 "自然老死"、"疾病"、"意外" |
| score | INT | 人生评分（0-100） |
| ending_title | VARCHAR(50) | 结局标题，如 "人生落幕" |
| ending_title_name | VARCHAR(100) | 人生称号，如 "平凡之路" |
| ending_summary | TEXT | 人生总结（AI生成） |
| personality_analysis | TEXT | 性格分析（AI生成） |
| timeline_summary | JSON | 重要事件摘要 |
| created_at | DATETIME | 游戏开始时间 |
| finished_at | DATETIME | 游戏结束时间 |

---

## 3. events - 事件库

存储所有可能触发的人生事件。

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INT | 主键，自增 |
| event_id | VARCHAR(50) | 事件唯一标识，如 "evt_mod_001" |
| world | VARCHAR(20) | 所属世界: modern/xianxia/bazi |
| age_min | INT | 最小触发年龄 |
| age_max | INT | 最大触发年龄 |
| requires | JSON | 前置条件，如 ["married", "has_job"] |
| excludes | JSON | 排斥条件，如 ["has_child"] |
| title | VARCHAR(100) | 事件标题 |
| content | TEXT | 事件描述内容 |
| category | VARCHAR(50) | 事件类别: career/family/health/education... |
| tags | JSON | 事件标签，如 ["age:20-35", "loc:gym"] |
| type | VARCHAR(20) | 事件类型: choice=选择事件, ending=结局事件 |
| choices | JSON | 选项列表，如 [{"id":"a", "text":"选项A"}] |
| attr_changes | JSON | 各选项对应的属性变化 |
| money_changes | JSON | 各选项对应的金钱变化 |
| state_changes | JSON | 各选项对应的状态变化 |
| rarity | VARCHAR(20) | 稀有度: common/rare/epic |
| trigger_weight | INT | 触发权重（数值越高越容易被选中） |
| is_active | TINYINT | 是否启用: 0=禁用, 1=启用 |

---

## 4. talents - 天赋池

存储可抽取的天赋数据。

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INT | 主键，自增 |
| talent_id | VARCHAR(50) | 天赋唯一标识，如 "talent_mod_001" |
| world | VARCHAR(20) | 所属世界: modern/xianxia/bazi |
| name | VARCHAR(50) | 天赋名称，如 "神童"、"富二代" |
| grade | VARCHAR(5) | 品级: SS/S/A/B/C/D |
| description | TEXT | 天赋描述文本 |
| polarity | VARCHAR(10) | 极性: positive=正面, negative=负面 |
| age_group | VARCHAR(10) | 适用年龄段: 0-6/6-10/10-18/18-30/30-50/50+ |
| effect | JSON | 效果配置，如 {"stats_mod":{"intelligence":2}, "tags_add":["genius"]} |
| rarity | FLOAT | 抽取概率权重（0.01-1.0） |
| decay_config | JSON | 衰减配置，如 {"half_age":40, "null_age":60} |
| slot_weight | FLOAT | 槽位权重（冲突时保留权重高的） |
| is_premium | BOOLEAN | 是否高级天赋 |
| is_active | TINYINT | 是否启用: 0=禁用, 1=启用 |

---

## 5. diaries - 玩家日记表

存储游戏过程中的日记条目。

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INT | 主键，自增 |
| game_id | VARCHAR(36) | 关联的游戏ID |
| player_id | VARCHAR(36) | 玩家ID（预留字段） |
| age | INT | 记录时的年龄 |
| content | TEXT | 日记内容 |
| event_title | VARCHAR(100) | 关联的事件标题 |
| attrs_snapshot | JSON | 当时的属性快照 |
| created_at | DATETIME | 创建时间 |

---

## 6. relationships - NPC关系表

存储玩家与NPC的关系数据。

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INT | 主键，自增 |
| game_id | VARCHAR(36) | 关联的游戏ID |
| player_id | VARCHAR(36) | 玩家ID |
| npc_id | VARCHAR(100) | NPC标识 |
| intimacy | INT | 亲密度（-100到100） |
| status | VARCHAR(20) | 关系状态: stranger=陌生人/acquaintance=熟人/friend=朋友/close_friend=密友/lover=恋人/rival=对手/enemy=敌人 |
| history | JSON | 互动历史记录 |
| met_at | DATETIME | 初次相识时间 |
| updated_at | DATETIME | 最后更新时间 |

---

## 7. statistics - 统计数据表

存储全局统计数据。

| 字段名 | 类型 | 说明 |
|--------|------|------|
| id | INT | 主键，自增 |
| stat_type | VARCHAR(50) | 统计类型: death_cause=死亡原因/age_dist=年龄分布/world_dist=世界分布 |
| stat_key | VARCHAR(100) | 统计键，如 "自然老死"、"20s"、"modern" |
| stat_value | INT | 统计值（计数） |
| updated_at | DATETIME | 最后更新时间 |

---

## 索引说明

### games 表
- `idx_games_world`: 按世界类型查询
- `idx_games_finished`: 按完成状态查询

### game_records 表
- `idx_records_world`: 按世界类型查询
- `idx_records_score`: 按评分排序
- `idx_records_death_age`: 按死亡年龄排序

### events 表
- `idx_events_world_age`: 按世界和年龄范围查询
- `idx_events_category`: 按类别查询

### talents 表
- `idx_talents_world_age`: 按世界和年龄段查询
- `idx_talents_polarity`: 按极性查询

### diaries 表
- `idx_diaries_game_age`: 按游戏ID和年龄查询

### relationships 表
- `idx_relations_game`: 按游戏ID查询
- `idx_relations_player_npc`: 按玩家和NPC查询

### statistics 表
- `idx_stats_type_key`: 按统计类型和键查询（唯一索引）
