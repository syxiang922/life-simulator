# AI 人生模拟器

基于 AI 驱动的人生模拟游戏，玩家通过选择天赋、分配属性、做出抉择来体验一段随机生成的人生旅程。

## 技术栈

- **前端**: Vue 3 + Element Plus + Vite
- **后端**: Python FastAPI + SQLAlchemy + MySQL
- **AI**: 接入外部 AI API（支持流式输出）

## 核心模块

```
server/
├── main.py                    # 应用入口
├── config.py                  # 配置（MySQL/AI）
├── cache.py                   # 数据加载（事件库）
├── data/
│   ├── talent_data.py         # 天赋池数据
│   └── event_data.py          # 事件库数据
├── event_matcher.py           # 事件匹配引擎
├── ai_prompts.py              # AI提示词模板
├── validators.py              # AI输出JSON校验器
├── systems/
│   ├── talent_slots.py        # 天赋槽位限制、衰减
│   ├── realm.py               # 修仙境界系统
│   ├── social.py              # 评论系统
│   ├── analytics.py           # 统计追踪、年度日记
│   └── relationship.py        # NPC关系系统
├── services/
│   └── game_service.py        # 核心业务逻辑
├── routes/
│   ├── play.py                # 游戏API路由
│   ├── talent.py              # 天赋API路由
│   ├── query.py               # 查询API路由
│   └── economy.py             # 日记/关系API路由
├── models/
│   ├── game.py                # 游戏模型
│   └── event.py               # 事件模型
└── database.py                # MySQL连接
```

## 功能清单

### 1. 世界选择

| 世界 | 主题 | 属性体系 |
|------|------|----------|
| 现代都市 | 平凡世界，不凡人生 | 健康、家境、智慧、人缘、颜值（15点） |
| 凡人修仙 | 逆天改命，问道长生 | 体质、战力、悟性、气运（12点） |
| 八字世界 | 天命所归，命由天定 | 由八字天干地支决定属性 |

### 2. 天赋系统

天赋按年龄段划分，抽卡时根据玩家当前年龄匹配对应天赋池：

- 最多持有5个天赋（槽位机制）
- 身体型天赋：40岁半衰，60岁失效
- 心智型天赋：70岁半衰，80岁失效
- 游戏中途在特定年龄（18、28、38、48、58、68、78、88、98）可抽取天赋

### 3. 事件系统

**事件类型：**
- `choice` - 分支选择事件（3个选项）
- `ending` - 死亡/结局事件（无选项，直接结束）

**标签系统：**
- `age:20-35` - 年龄范围
- `loc:gym` - 地点标签
- `stat:health>=3` - 属性阈值
- `category:career` - 事件分类

### 4. 事件匹配引擎

每次需要生成事件时，系统通过匹配引擎从事件库中筛选：

**匹配规则：**
- **硬性条件**（必须满足）：年龄区间、属性阈值、状态要求
- **软性条件**（加分项）：玩家持有的标签、场景匹配

### 5. 偶遇系统

**触发概率公式：**
```
P = (人缘属性 * 0.01) + 地点人流量系数
```

**匹配规则：**
- 从"已完成游戏"中随机抽取
- 同世界类型
- 数据脱敏：仅提取公开信息

### 6. AI提示词系统

- 严格的JSON输出格式要求
- 属性平衡规则（高风险高回报）
- 状态流转规则（add/remove标签）
- 年龄阶段约束

### 7. 其他功能

- **角色创建**: 昵称（随机生成）、性别、属性点分配、八字选择
- **出生背景**: AI根据属性和天赋生成
- **流式输出**: SSE实时显示AI生成进度
- **打字机效果**: 事件文本逐字显示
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
│  推进年龄，触发普通事件（事件库匹配）             │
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
展示死亡原因 → 点击进入AI总结 → 结局展示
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
| GET | `/api/life/diary/:gameId` | 查询年度日记 |
| GET | `/api/life/relations/:gameId` | 查询所有关系 |
| GET | `/api/health` | 健康检查 |

## 快速开始

### 环境要求

- Node.js >= 16
- Python >= 3.10
- MySQL >= 5.7

### 后端启动

```bash
cd server
pip install -r requirements.txt
# 配置 .env 文件
python main.py
```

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
AI_ENDPOINT=https://your-ai-endpoint
AI_API_KEY=your_api_key
AI_MODEL=your_model_name
```
