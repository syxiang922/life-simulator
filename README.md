# AI 人生模拟器

基于 AI 驱动的人生模拟游戏，玩家通过选择天赋、分配属性、做出抉择来体验一段随机生成的人生旅程。

## 技术栈

- **前端**: Vue 3 + Element Plus + Vite
- **后端**: Python FastAPI + SQLAlchemy + MySQL + Redis
- **AI**: 接入外部 AI API（支持流式输出）
- **缓存**: Redis（天赋池、事件库、在线状态、排行榜）

## 架构设计

### 数据存储分层

| 层级 | 存储 | 内容 | 特点 |
|------|------|------|------|
| 缓存层 | Redis | 天赋池、事件库、在线玩家状态、排行榜、商店、关系、运势、日记、统计 | 游戏启动时一次性加载，高频读写 |
| 持久层 | MySQL | 玩家最终档案、历史日志、游戏存档 | 仅存档/结算/管理时写入 |

### 核心模块

```
server/
├── main.py                    # 应用入口 + Redis预热
├── config.py                  # 配置（MySQL/Redis/AI）
├── redis_client.py            # Redis连接池 + 操作封装
├── cache.py                   # 缓存层（天赋/事件加载、排行榜、在线状态）
├── data/
│   ├── talent_data.py         # 天赋池数据（按年龄段/品质/正负面）
│   └── event_data.py          # 事件库数据（标签匹配/分支/状态流转）
├── event_matcher.py           # 事件匹配引擎（硬性/软性条件评分）
├── ai_prompts.py              # AI提示词模板（叙事引擎/偶遇/校验规则）
├── validators.py              # AI输出JSON校验器 + 断路器
├── systems/
│   ├── talent_slots.py        # 天赋槽位限制、衰减、替换
│   ├── world_system.py        # 世界年份、时代定义
│   ├── legacy.py              # 遗传/业力/传承
│   ├── economy.py             # 人生点数、每日商店
│   ├── social.py              # 评论系统
│   ├── analytics.py           # 统计追踪、年度日记
│   ├── relationship.py        # NPC关系系统
│   └── fortune.py             # 年度运势、水逆
├── services/
│   └── game_service.py        # 核心业务逻辑
├── routes/
│   └── game.py                # API路由
├── models/
│   ├── game.py                # 游戏模型
│   └── event.py               # 事件/主线模型
└── database.py                # MySQL连接
```

## 功能清单

### 1. 世界选择

| 世界 | 主题 | 属性体系 |
|------|------|----------|
| 现代都市 | 平凡世界，不凡人生 | 健康、家境、智慧、人缘、颜值（15点） |
| 凡人修仙 | 逆天改命，问道长生 | 体质、战力、悟性、气运（12点） |
| 八字世界 | 天命所归，命由天定 | 由八字天干地支决定属性 |

### 2. 天赋系统（重构）

天赋按年龄段划分，抽卡时根据玩家当前年龄匹配对应天赋池：

**天赋结构：**
```json
{
  "id": "talent_mod_001",
  "name": "早慧",
  "grade": "B",
  "desc": "比同龄人更早学会说话和走路，认知能力超常。",
  "effect": {
    "stats_mod": {"intelligence": 1},
    "tags_add": ["early_bloomer"]
  },
  "rarity": 0.20
}
```

**年龄段划分：**

| 年龄段 | 正面天赋示例 | 负面天赋示例 |
|--------|-------------|-------------|
| 0-6岁 | 早慧、壮实如牛、人见人爱、富二代 | 体弱多病、发育迟缓、爱哭鬼 |
| 6-10岁 | 学霸苗子、运动小将、交际小能手 | 多动症、小胖墩、拖延症早期 |
| 10-18岁 | 颜值觉醒、编程天才、学生会主席 | 叛逆少年、网瘾少年、偏科王 |
| 18-30岁 | 名校光环、创业成功、投资眼光 | 失业危机、赌徒心理、月光族 |
| 30-50岁 | 事业巅峰、投资翻倍、贵人相助 | 中年危机、投资失败、三高缠身 |
| 50+岁 | 退休生活家、儿孙满堂、老当益壮 | 慢性病缠身、空巢老人、被骗养老钱 |

**品质等级：**

| 品质 | 权重 | 出现概率 |
|------|------|----------|
| SS 传说 | 0.03 | 3% |
| S 史诗 | 0.07 | 7% |
| A 稀有 | 0.15 | 15% |
| B 优良 | 0.25 | 25% |
| C 普通 | 0.30 | 30% |
| D 劣质 | 0.20 | 20% |

### 3. 事件系统（重构）

**事件结构：**
```json
{
  "id": "evt_mod_009",
  "title": "健身房的奇遇",
  "content": "你在健身房举铁时，感觉周围人都在看你...",
  "tags": ["age:20-35", "loc:gym", "stat:health>=3"],
  "type": "choice",
  "choices": [
    {"id": "a", "text": "展示实力", "next_stage": "show_off"},
    {"id": "b", "text": "请教教练", "next_stage": "ask_coach"},
    {"id": "c", "text": "低调离开", "next_stage": "leave"}
  ],
  "attr_changes": [{"appearance":1,"social":1}, {"health":1,"intelligence":1}, {}],
  "money_changes": [0, -2000, 0],
  "state_changes": [{}, {"add":["fitness"],"remove":[]}, {}],
  "requires": ["age:20-35", "attr_health_3"],
  "excludes": [],
  "rarity": "common"
}
```

**事件类型：**
- `choice` - 分支选择事件（3个选项）
- `ending` - 死亡/结局事件（无选项，直接结束）

**标签系统：**
- `age:20-35` - 年龄范围
- `loc:gym` - 地点标签
- `stat:health>=3` - 属性阈值
- `category:career` - 事件分类

### 4. 事件匹配引擎

每次需要生成事件时，系统通过匹配引擎从 Redis 事件库中筛选：

**匹配规则：**
- **硬性条件**（必须满足）：年龄区间、属性阈值（如 `attr_health_3` 表示 health >= 3）、状态要求（如 `in_school`、`married`）
- **软性条件**（加分项）：玩家持有的标签（天赋标签）、场景匹配、事件分类偏好

**评分公式：**
```
Match_Score = (硬条件满足 ? 1 : 0) * (软条件匹配数量 + 1)
```

取分数最高的 Top 6 事件进入随机池，按分数加权随机选取。

### 5. 偶遇系统（重构）

**触发概率公式：**
```
P = (人缘属性 * 0.01) + 地点人流量系数
```
（修仙世界使用气运属性代替人缘）

**匹配规则：**
- 从"活跃玩家库"中随机抽取
- 年龄差 < 5岁
- 同世界类型
- 数据脱敏：仅提取公开信息（姓名、外貌、显性状态），屏蔽内心独白和私密资产

**AI偶遇提示词：**
- 严禁编造档案中未包含的信息
- 严禁描写被偶遇者的心理活动
- 仅描述外在表现和简单互动

### 6. AI提示词系统（重构）

**叙事引擎 System Prompt 包含：**
- 严格的JSON输出格式要求
- 属性平衡规则（高风险高回报）
- 状态流转规则（add/remove标签）
- 隐藏标签机制（埋伏笔触发后续事件）
- 死亡/结局事件规则

**JSON校验规则：**
- `choices`、`attr_changes`、`money_changes`、`state_changes` 数组长度必须一致
- 选项id必须为 "a", "b", "c" 且按序排列
- 选项文案不超过5个汉字
- 严禁出现完美选项（全加属性不花钱，除非品质为SS）
- 状态流转互斥：`requires` 和 `excludes` 不能包含相同标签

### 7. 天赋槽位与衰减系统

- 最多持有3个天赋（槽位机制）
- 新天赋可替换权重最低的旧天赋（`slot_weight`）
- 身体型天赋：40岁半衰，60岁失效
- 心智型天赋：70岁半衰，80岁失效
- 衰减后 `stats_mod` 数值按比例缩小

### 8. 世界演化系统

- Redis维护全局 `world_year`，每局游戏推进
- 时代定义（1990s–2040s+），每个时代有特征事件
- AI提示中注入时代背景，事件融入时代特征

### 9. 遗传/业力/传承系统

- **业力**：善恶选择积累 karma（-20~+20/次）
- karma > 100 → 下次游戏SSR概率×2
- karma < -100 → 下次游戏属性×0.5
- **传承**：死亡时保存遗产，下次游戏可继承10%财富 + 50%概率继承天赋
- **家族声誉**：同姓玩家累计贡献家族buff

### 10. 经济/商店系统

- **人生点数**：完成游戏/高分/每日登录获得
- **每日商店**：每天3个SR/SSR天赋可购买
- **奖励规则**：完成+50分，高分(≥90)额外+50分

### 11. 评论系统

- 基于关键词检测事件类别（暴富/失恋/入狱/成名/生病等8类）
- 每类5条预设评论，随机抽取3条
- 存储在Redis `comments:{event_hash}`

### 12. 分析/日记系统

- **统计**：死亡原因/职业/年龄/世界分布
- **年度日记**：每年自动记录，AI生成带情感的年度总结
- **临终回顾**：提取人生高光时刻，生成临终回忆

### 13. 关系系统

- Redis存储亲密度（-100~100），自动更新关系状态
- 状态：陌生人/熟人/朋友/密友/恋人/对手/敌人
- 亲密度触发事件（求婚/结拜/复仇/陷害等）

### 14. 运气系统

- 每年随机运势（1-10分）：大凶/小凶/平/小吉/大吉
- 15%概率触发水逆，负面事件概率×1.5
- 运势modifier影响事件生成
- AI提示中注入运势hint

### 15. AI断路器

- Redis计数失败次数，3次后打开断路器
- 断路器打开时返回安全事件（预设的平淡事件）
- 成功调用后自动重置

### 16. 其他功能

- **角色创建**: 昵称（随机生成）、性别、属性点分配、八字选择
- **出生背景**: AI根据属性和天赋生成
- **流式输出**: SSE实时显示AI生成进度
- **打字机效果**: 事件文本逐字显示
- **排行榜**: Redis存储，按评分/寿命排序
- **游戏中抽卡**: 特定年龄触发天赋抽取
- **AI总结**: 人生总结、称号、评分、性格分析

## 游戏流程

```
选择世界 → 抽取天赋(按年龄段) → 创建角色 → AI生成出生背景
    ↓
点击开始人生 → 事件匹配引擎选取第一个事件 + 3选项
    ↓
┌──────────────────────────────────────────────┐
│  选择一个选项                                   │
│      ↓                                        │
│  AI续写剧情 + JSON校验 + 属性变化               │
│      ↓                                        │
│  推进年龄，触发普通事件（Redis事件库匹配）        │
│      ↓                                        │
│  判断抽卡年龄 → 是 → 按年龄段抽取天赋           │
│      ↓                                        │
│  偶遇概率计算 → P = (人缘*0.01) + 人流量系数    │
│      ↓                                        │
│  事件匹配引擎选取下一个事件                      │
│      ↓                                        │
│  判断死亡 → 否 → 返回选择                       │
└──────────────────────────────────────────────┘
    ↓ (死亡)
AI总结 → Redis更新排行榜 → MySQL存档 → 结局展示
    ↓
再来一次
```

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/life/draw-talents` | 抽取天赋（支持年龄参数） |
| POST | `/api/life/refresh-talent` | 刷新单个天赋 |
| POST | `/api/life/create` | 创建游戏 |
| POST | `/api/life/init-story?stream=1` | 初始化出生背景（SSE） |
| POST | `/api/life/choose?stream=1` | 做出选择/推进剧情（SSE） |
| POST | `/api/life/mid-game-draw` | 游戏中按年龄抽取天赋 |
| POST | `/api/life/mid-game-select` | 游戏中选择天赋（含属性修正） |
| POST | `/api/life/finish` | 结束游戏 + AI总结 |
| POST | `/api/life/restart` | 重新开始 |
| GET | `/api/life/leaderboard` | 排行榜 |
| GET | `/api/life/history` | 游戏历史 |
| GET | `/api/life/history/:id` | 游戏详情 |
| DELETE | `/api/life/history/:id` | 删除记录 |
| GET | `/api/life/random-character` | 随机角色 |
| GET | `/api/life/shop` | 每日商店（?refresh=1刷新） |
| POST | `/api/life/shop/buy` | 购买商店天赋 |
| GET | `/api/life/points/:gameId` | 查询人生点数 |
| GET | `/api/life/legacy/:gameId` | 查询传承遗产 |
| GET | `/api/life/diary/:gameId` | 查询年度日记（?limit=50） |
| GET | `/api/life/fortune/:gameId/:age` | 查询某年运势 |
| GET | `/api/life/relations/:gameId` | 查询所有关系 |
| GET | `/api/life/stats` | 全局统计 |
| GET | `/api/health` | 健康检查（含Redis状态） |

## 快速开始

### 环境要求

- Node.js >= 16
- Python >= 3.10
- MySQL >= 5.7
- Redis >= 6.0

### 后端启动

```bash
cd server
pip install -r requirements.txt
# 配置 .env 文件
python main.py
```

启动时自动将天赋池和事件库加载到 Redis。

### 前端启动

```bash
cd web
npm install
npm run dev
```

前端运行在 `http://localhost:5760`，自动代理到后端。

### 环境变量

```
DB_HOST=localhost
DB_PORT=3306
DB_NAME=life_simulator
DB_USER=root
DB_PASS=your_password
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_DB=0
REDIS_PASSWORD=
AI_ENDPOINT=https://your-ai-endpoint
AI_API_KEY=your_api_key
AI_MODEL=your_model_name
```
