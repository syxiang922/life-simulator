# AI 人生模拟器

一个以 AI 叙事为核心的人生模拟游戏。玩家从世界选择、天赋抽取、角色创建开始，进入由 AI 和事件系统共同驱动的人生流程，在不同年龄节点做出选择，经历成长、转折、死亡与结局总结。

## 项目概览

- 前端：Vue 3 + Element Plus + Vite
- 后端：FastAPI + SQLAlchemy + MySQL
- AI：兼容 OpenAI 风格接口，支持流式输出
- 运行形态：PC 优先，单列固定舞台，页面宽度按 490px 设计，同时兼容手机收缩显示

## 当前核心特性

### 1. 世界与角色创建

- 支持 `现代都市 / 凡人修仙 / 八字世界`
- 现代世界和修仙世界使用属性点分配
- 八字世界使用四柱输入
- 支持昵称、性别、随机昵称

### 2. 天赋系统

- 开局抽取一组天赋卡
- 支持翻牌、单张刷新、确认选择
- 游戏中途会在固定年龄节点触发再次抽天赋
- 中途抽天赋会暂停主流程，选完后再恢复人生事件

当前中途抽天赋年龄：

- `18 / 28 / 38 / 48 / 58 / 68 / 78 / 88 / 98`

### 3. AI 出生背景与事件生成

- 创建角色后由 AI 生成出生背景
- 点击开始人生后进入第一年事件
- 每次选择后，由 AI 续写结果文本并生成下一事件
- 结局页的 `称号 / 评分 / 总结` 必须由 AI 返回，不再本地伪造

### 4. 事件流展示

游戏内事件流当前遵循这套顺序：

1. 出生背景
2. 点击开始人生
3. 当前年龄结果文本
4. 普通事件或附加日志
5. 如命中中途抽天赋，则先进入抽天赋流程
6. 抽完天赋后再继续展示该年龄的下一张选择事件
7. 玩家做出选择，进入下一年龄

### 5. 年龄语义约束

项目已经对低龄事件做了额外限制，避免 AI 产生明显违和内容：

- `0-3岁`：只允许婴幼儿反应型选项，如哭闹、依赖、发呆
- `4-6岁`：只允许儿童级别的小反应或小选择
- 幼年阶段不应出现“你的钱包”“你的手机”“你投资”“你辞职”这类成人语境
- 幼年花费会表述为家庭支出，而不是儿童自己承担生活费

### 6. 金额一致性

项目已经增加金额对齐规则：

- AI 文案中如果写了具体金额，展示的 `money` 扣增必须与文案一致
- 不再重复叠加 `money_change` 和 `attrChange.money`
- 如果存在金钱变化但文案没写金额，后端会补齐金额说明，避免玩家只看到扣钱看不到原因

## 目录结构

```text
server/
  main.py                  # FastAPI 入口
  config.py                # 数据库 / AI 配置
  database.py              # 数据库连接
  ai_prompts.py            # AI 提示词模板
  validators.py            # AI 返回结构校验
  event_matcher.py         # 事件匹配
  cache.py                 # 事件缓存
  data/
    event_data.py          # 事件数据
    talent_data.py         # 天赋数据
  models/
    game.py                # 游戏与配置模型
    event.py               # 事件模型
  routes/
    play.py                # 主游戏接口
    admin.py               # 后台接口
  services/
    game_service.py        # AI 调用、天赋、年度事件等核心服务
  systems/
    fortune.py             # 运势 / 厄运事件
    talent_slots.py        # 天赋槽与衰减
    social.py              # 评论系统
    analytics.py           # 日记与统计
    relationship.py        # 关系系统
    legacy.py              # 因果 / 业力
    world_system.py        # 世界年份与时代上下文

web/
  src/
    api/                   # 前端请求封装
    views/
      LifeSimulator.vue    # 主游戏页面
      admin/               # 后台页面
```

## 主要接口

### 游戏流程

- `POST /api/life/draw-talents`
- `POST /api/life/refresh-talent`
- `POST /api/life/create`
- `POST /api/life/init-story?stream=1`
- `POST /api/life/choose?stream=1`
- `POST /api/life/mid-game-draw`
- `POST /api/life/mid-game-select`
- `POST /api/life/finish`
- `POST /api/life/restart`

### 查询与恢复

- `GET /api/life/check-ip`
- `GET /api/life/continue/:gameId`
- `GET /api/life/leaderboard`
- `GET /api/life/history`

### 其他

- `GET /api/health`

## 当前玩法说明

### 标准流程

1. 选择世界
2. 抽取并确认开局天赋
3. 输入昵称、性别，分配属性或填写八字
4. 创建角色
5. AI 生成出生背景
6. 点击开始人生
7. 逐年经历事件与选择
8. 中途可能触发抽天赋
9. 死亡后进入 AI 结局总结

### 继续游玩

- 前端会根据设备 ID 检查未完成存档
- 如果存在未完成人生，首页会显示 `继续游玩 / 重新开始`
- 如果出生背景生成失败，不会直接掉进空白游玩页，而会停留在可恢复入口

## 运行方式

### 环境要求

- Node.js >= 16
- Python >= 3.10
- MySQL >= 5.7

### 后端启动

```bash
cd server
pip install -r requirements.txt
python main.py
```

### 前端启动

```bash
cd web
npm install
npm run dev
```

默认前端开发地址：

- [http://localhost:5760](http://localhost:5760)

## 环境变量

后端主要配置项示例：

```env
DB_HOST=localhost
DB_PORT=3306
DB_NAME=life_simulator
DB_USER=root
DB_PASS=your_password

AI_ENDPOINT=https://your-ai-endpoint
AI_API_KEY=your_api_key
AI_MODEL=your_model_name
AI_TEMPERATURE=0.9
```

## AI 配置说明

- 后台允许配置较大的 `max_tokens`
- 但实际请求会在服务端按当前兼容接口的上限进行裁剪，避免请求直接 400
- 结局生成会校验关键字段完整性，AI 返回不完整时会重试

## 已知说明

- 当前项目仍有一处偶发的 Vite 构建配置问题：有时会出现 `index.html` 被识别为绝对路径的报错，这不是游戏逻辑本身的问题
- 存档、事件缓存和 AI 生成结果之间存在历史旧数据时，旧时间线不会自动回写，只对新生成流程生效

## 后续建议

- 继续收紧低龄事件数据库
- 为金额变化增加更严格的自动校验与回写
- 完整收回到 AI 优先模式，减少数据库模板直接裸出给玩家的情况
- 为 README 增加后台管理说明和数据库初始化步骤
