<!--
  LifeSimulator.vue —— AI 人生模拟器主组件
  包含完整的人生模拟游戏流程：选择世界 → 抽取天赋 → 分配属性 → 进行人生 → 结局展示
  另外还包含排行榜和游戏中途抽天赋等子流程
-->
<template>
  <div class="life-page">
    <div class="life-container">
      <!-- 第一步：世界选择页面 -->
      <div v-if="step === 'world'" class="step-section">
        <div class="lb-badge" @click="goToLeaderboard">排行榜</div>
        <div class="section-title">AI 人生模拟器</div>
        <div class="section-desc">选择一个世界，开始你的人生旅程</div>
        <div v-if="ipChecking" class="ongoing-check" style="text-align:center;padding:12px 0;color:#999">检测存档中...</div>
        <div v-else-if="ongoingGame" class="ongoing-panel">
          <div class="ongoing-title">检测到未完成的人生</div>
          <div class="ongoing-info">
            <el-tag size="small">{{ WORLD_NAMES[ongoingGame.world] }}</el-tag>
            <el-tag size="small" type="info">{{ ongoingGame.gender }}</el-tag>
            <el-tag v-if="ongoingGame.nickname" size="small" type="success">{{ ongoingGame.nickname }}</el-tag>
            <el-tag size="small" type="warning">{{ ongoingGame.age }}岁</el-tag>
          </div>
          <div class="ongoing-actions">
            <el-button type="primary" size="large" round @click="doContinueGame" class="btn-main">继续游玩</el-button>
            <el-button size="large" round @click="doAbandonGame" :loading="restarting" class="btn-back">重新开始</el-button>
          </div>
        </div>
        <template v-else>
        <div class="world-cards">
          <div v-for="w in worlds" :key="w.key" :class="['world-card', { selected: form.world === w.key }]" @click="form.world = w.key">
            <div class="world-icon">{{ w.icon }}</div>
            <div class="world-name">{{ w.name }}</div>
            <div class="world-desc">{{ w.desc }}</div>
          </div>
        </div>
        <div class="step-actions">
          <el-button type="primary" size="large" round @click="goToTalents" :disabled="!form.world" class="btn-main">开始这一世</el-button>
        </div>
        </template>
      </div>

      <!-- 第二步：天赋抽取页面 -->
      <div v-if="step === 'talents'" class="step-section">
        <div class="section-title">{{ selectedTalent ? '你选择了' : '请选择你的天赋' }}</div>
          <!-- 已选择天赋后的确认展示 -->
          <div v-if="selectedTalent" class="talent-result">
          <div :class="['talent-card-final', selectedTalent.negative ? 'neg-' + selectedTalent.rarity : selectedTalent.rarity]">
            <div class="talent-rarity-tag">{{ rarityNames[selectedTalent.rarity] }}</div>
            <div class="talent-name">{{ selectedTalent.name }}</div>
            <div class="talent-desc">{{ selectedTalent.desc }}</div>
          </div>
          </div>
          <!-- 已翻出的天赋卡列表，点击翻牌或选择 -->
          <div v-else-if="drawnTalents.length > 0" class="talent-list">
          <div v-for="(t, idx) in drawnTalents" :key="idx" :class="['talent-card-item', t.negative ? 'neg-' + t.rarity : t.rarity, { revealed: t.revealed, selected: selectedIdx === idx }]" @click="handleCardClick(idx)">
            <template v-if="t.revealed">
              <div class="talent-rarity-tag">{{ rarityNames[t.rarity] }}</div>
              <div class="talent-name">{{ t.name }}</div>
              <div class="talent-desc">{{ t.desc }}</div>
              <div class="card-refresh-btn" :style="{ visibility: t.refreshed ? 'hidden' : 'visible' }">
                <el-button size="small" round @click.stop="refreshCard(idx)" :loading="refreshingIdx === idx">🔄 换一张</el-button>
              </div>
            </template>
          <!-- 结局内容：标题、评分、最终属性、抉择时间线、AI点评 -->
          <template v-else>
              <div class="card-mystery">✦</div>
              <div class="card-mystery-text">点击翻牌</div>
            </template>
          </div>
          </div>
          <!-- 尚未抽牌时的提示 -->
          <div v-else class="draw-hint">
          <div class="draw-hint-icon">🎴</div>
          <p>命运之手已准备好</p>
        </div>
        <div class="step-actions">
          <el-button size="large" round @click="step = 'world'" class="btn-back">返回</el-button>
          <el-button v-if="drawnTalents.length === 0" type="primary" size="large" round @click="doDrawTalents" :loading="drawing" :disabled="!form.world" class="btn-main">揭示命运</el-button>
          <el-button v-else-if="!selectedTalent" type="primary" size="large" round @click="handleRevealFate" :disabled="selectedIdx === -1" class="btn-main">确认选择</el-button>
          <el-button v-else type="primary" size="large" round @click="goToAttrs" class="btn-main">开始分配属性</el-button>
        </div>
      </div>

      <!-- 第三步：属性分配页面 -->
      <div v-if="step === 'attrs'" class="step-section">
        <div class="section-title">{{ currentWorldName }} · 属性分配</div>
        <div class="talent-bar">
          <span class="talent-bar-label">天赋：</span>
          <el-tag v-if="selectedTalent" :type="selectedTalent.rarity === 'epic' ? 'danger' : selectedTalent.rarity === 'rare' ? 'warning' : 'info'" size="small">{{ selectedTalent.name }}</el-tag>
        </div>
        <div class="nickname-row">
          <el-input v-model="form.nickname" placeholder="输入昵称（可选）" size="large" maxlength="12" clearable style="max-width:240px">
            <template #prefix><span style="font-size:18px">👤</span></template>
          </el-input>
          <el-button size="large" @click="randomNickname" style="margin-left:8px">🎲 随机</el-button>
        </div>
        <div class="gender-row">
          <span class="gender-label">性别</span>
          <el-radio-group v-model="form.gender" size="large">
            <el-radio-button value="男">👦 男</el-radio-button>
            <el-radio-button value="女">👧 女</el-radio-button>
          </el-radio-group>
        </div>
        <!-- 八字世界的八字输入区域 -->
        <template v-if="form.world === 'bazi'">
          <div class="bazi-section">
            <div class="bazi-title">选择你的八字</div>
            <el-row :gutter="12" v-for="(label, idx) in baziLabels" :key="idx">
              <el-col :xs="6" :sm="4"><div class="bazi-label">{{ label }}</div></el-col>
              <el-col :xs="9" :sm="10">
                <el-select v-model="form.bazi[baziKeys[idx].gan]" placeholder="天干" size="large" style="width:100%">
                  <el-option v-for="g in tianGan" :key="g" :label="g" :value="g" />
                </el-select>
              </el-col>
              <el-col :xs="9" :sm="10">
                <el-select v-model="form.bazi[baziKeys[idx].zhi]" placeholder="地支" size="large" style="width:100%">
                  <el-option v-for="z in diZhi" :key="z" :label="z" :value="z" />
                </el-select>
              </el-col>
            </el-row>
          </div>
        </template>
        <template v-else>
          <div class="points-info"><span class="points-text">剩余点数：<span :class="{ warn: remainingPoints < 0 }">{{ remainingPoints }}</span></span><el-button size="small" round class="btn-random" @click="randomizeAttrs">🎲 随机</el-button></div>
          <div class="attr-list">
            <div class="attr-row" v-for="(item, key) in attrConfig" :key="key">
              <div class="attr-emoji">{{ item.emoji }}</div>
              <div class="attr-label">{{ item.label }}</div>
              <div class="attr-slider-wrap"><el-slider v-model="form.attrs[key]" :min="0" :max="5" :step="1" :show-tooltip="false" @input="clampAttrs(key)" /></div>
              <div class="attr-value">{{ form.attrs[key] }}</div>
            </div>
          </div>
        </template>
        <div class="step-actions">
          <el-button size="large" round @click="step = 'talents'" class="btn-back">返回</el-button>
          <el-button type="primary" size="large" round :disabled="!canCreate" @click="createAndEnter" :loading="creating" class="btn-main">开始人生</el-button>
        </div>
      </div>

      <!-- 第四步：游戏进行中页面 -->
      <div v-if="step === 'playing'" class="step-section step-playing">
        <div class="game-top-bar">
          <!-- 顶部信息栏：昵称、性别、世界、年龄、重新开始按钮 -->
          <div class="game-header">
            <div class="game-info">
              <el-tag v-if="gameData.nickname" size="small" type="success">{{ gameData.nickname }}</el-tag>
              <el-tag size="small">{{ gameData.gender }}</el-tag>
              <el-tag size="small" type="info">{{ currentWorldName }}</el-tag>
              <el-tag size="small" type="warning">{{ gameData.age }}岁</el-tag>
            </div>
            <el-button size="small" @click="doRestart" :loading="restarting">重新开始</el-button>
          </div>
          <!-- 属性栏：当前各属性值和天赋标签 -->
          <div class="attr-bar-horizontal">
            <div class="abh-attrs">
              <div v-for="(item, key) in currentAttrConfig" :key="key" class="abh-item">
                <span class="abh-emoji">{{ item.emoji }}</span>
                <span class="abh-label">{{ item.label }}</span>
                <span class="abh-value">{{ displayAttrs[key] ?? gameData.attrs[key] ?? 0 }}</span>
              </div>
              <div class="abh-item">
                <span class="abh-emoji">💵</span>
                <span class="abh-label">金钱</span>
                <span class="abh-value">{{ displayAttrs.money ?? gameData.attrs.money ?? 0 }}</span>
              </div>
            </div>
            <div v-if="gameData.talents && gameData.talents.length" class="abh-talents">
              <span class="abh-talents-label">天赋</span>
              <el-tag v-for="t in gameData.talents" :key="t.name" :type="talentTagType(t)" size="small">{{ t.name }}</el-tag>
            </div>
            <div v-if="gameData.playerTags && gameData.playerTags.length" class="abh-status">
              <span class="abh-status-label">状态</span>
              <el-tag v-for="tag in displayPlayerTags" :key="tag" :type="statusTagType(tag)" size="small">{{ statusTagLabel(tag) }}</el-tag>
            </div>
          </div>
          <!-- 初始背景故事面板（点击开始人生） -->
          <div v-if="background && !gameStarted" class="panel intro-panel" @click="!choosing && startGame()">
            <div class="background-text">{{ background }}</div>
            <div v-if="choosing" class="loading-box">
              <el-icon class="loading-icon" :size="20"><Loading /></el-icon><span>AI正在生成你的命运...</span>
            </div>
            <div v-if="!choosing" class="click-hint">点击任意处开始人生</div>
          </div>
        </div>
        <!-- 人生动态消息区域：时间线、事件、选择、偶遇 -->
        <div class="game-feed-area">
          <div v-if="gameStarted" class="panel feed-panel" @click="onFeedClick">
            <div class="feed-list" ref="feedRef">
              <div v-for="(item, idx) in feedItems" :key="idx" class="feed-item">
                <div v-if="item.type === 'log'" class="feed-entry">
                  <div v-if="item.age >= 0" class="feed-age">{{ item.age }}岁</div>
                  <div class="feed-text">{{ item.text }}<span v-if="item.typewriting" class="typewriter-cursor">▊</span></div>
                  <div v-if="item.attrChange && Object.keys(item.attrChange).filter(k => item.attrChange[k] !== 0).length" class="feed-changes">
                    <span v-for="(v, k) in item.attrChange" :key="k" v-show="v !== 0" :class="['change-tag', v > 0 ? 'up' : 'down']">{{ allAttrLabels[k] || k }} {{ v > 0 ? '+' : '' }}{{ v }}</span>
                  </div>
                </div>
                <div v-if="item.type === 'event'" class="feed-event-block">
                  <div class="event-age">{{ item.event.age || gameData.age }}岁</div>
                  <div v-if="item.event.title" class="event-title">{{ item.event.title }}</div>
                  <div class="event-desc">{{ item.event.description }}</div>
                  <div v-if="!choosing && pendingItems.length === 0 && feedItems.slice().reverse().find(fi => fi.type === 'event') === item" class="event-choices">
                    <div v-for="c in item.event.choices" :key="c.id" class="choice-btn" @click.stop="doChoose(c.id)">
                      <span class="choice-id">{{ c.id.toUpperCase() }}</span><span class="choice-text">{{ c.text }}</span>
                    </div>
                  </div>
                </div>
                <div v-if="item.type === 'choice'" class="feed-choice">
                  <div class="feed-age">{{ item.age }}岁</div>
                  <div class="choice-bubble">「{{ item.text }}」</div>
                </div>
                <div v-if="item.type === 'encounter'" class="feed-encounter">
                  <div class="encounter-icon">👤</div>
                  <div class="encounter-content">
                    <div class="encounter-label">来自其他玩家的人生</div>
                    <div class="encounter-header">
                      <span class="encounter-name">"{{ item.encounter.nickname || item.encounter.titleName || '神秘人' }}"</span>
                      <el-tag size="small" type="info">{{ item.encounter.gender }}</el-tag>
                      <el-tag v-if="item.encounter.currentAge" size="small" type="warning">{{ item.encounter.currentAge }}岁</el-tag>
                    </div>
                    <div class="encounter-talents" v-if="item.encounter.talents">天赋：{{ item.encounter.talents }}</div>
                    <div class="encounter-summary" v-if="item.encounter.summary">{{ item.encounter.summary }}</div>
                  </div>
                </div>
                <div v-if="item.type === 'death_hint'" class="feed-death-hint">
                  <div class="death-hint-text">{{ item.text }}</div>
                </div>
              </div>
              <div v-if="pendingItems.length > 0 && !choosing" class="feed-continue">点击继续...</div>
            </div>
          </div>
          <!-- AI思考中加载提示（非流式） -->
          <div v-if="choosing && gameStarted && !streamShowing" class="loading-box stream-loading-bar">
            <el-icon class="loading-icon" :size="20"><Loading /></el-icon><span>命运正在抉择中...</span>
          </div>
          <!-- AI流式输出文本展示 -->
          <div v-if="choosing && gameStarted && streamShowing" class="stream-box stream-loading-bar">
            <div class="stream-text">{{ streamText }}</div><span class="stream-cursor">▊</span>
          </div>
          <!-- 游戏初始化时AI生成加载状态 -->
          <div v-if="aiLoading && !gameStarted" class="panel">
            <div v-if="streamShowing" class="stream-box"><div class="stream-text">{{ streamText }}</div><span class="stream-cursor">▊</span></div>
            <div v-else class="loading-box"><el-icon class="loading-icon" :size="20"><Loading /></el-icon><span>AI正在生成你的命运...</span></div>
          </div>
        </div>
      </div>

      <!-- 游戏中途抽天赋弹窗 -->
      <div v-if="step === 'playing' && midDrawVisible" class="mid-draw-overlay">
        <div class="mid-draw-panel">
          <div class="mid-draw-title">{{ midDrawAge }}岁 · 命运馈赠</div>
          <div class="mid-draw-sub">{{ midDrawSelected ? '你获得了新天赋' : '选择一张天赋牌' }}</div>
          <!-- 中途抽天赋已选择结果展示 -->
          <div v-if="midDrawSelected" class="mid-draw-selected">
            <div :class="['talent-card-item', 'revealed', midDrawSelected.negative ? 'neg-' + midDrawSelected.rarity : midDrawSelected.rarity, 'selected']" style="pointer-events:none">
              <div class="talent-rarity-tag">{{ talentRarityText(midDrawSelected) }}</div>
              <div class="talent-name">{{ midDrawSelected.name }}</div>
              <div class="talent-desc">{{ midDrawSelected.desc }}</div>
            </div>
          </div>
          <!-- 中途抽天赋未选择时的卡牌列表 -->
          <div v-else class="talent-list" style="padding-top:0;min-height:auto">
            <div v-for="(t, idx) in midDrawCards" :key="idx" :class="['talent-card-item', t.negative ? 'neg-' + t.rarity : t.rarity, { revealed: t.revealed, selected: midDrawSelectedIdx === idx }]" @click="t.revealed ? (midDrawSelectedIdx = midDrawSelectedIdx === idx ? -1 : idx) : (t.revealed = true)">
              <template v-if="t.revealed">
                <div class="talent-rarity-tag">{{ talentRarityText(t) }}</div>
                <div class="talent-name">{{ t.name }}</div>
                <div class="talent-desc">{{ t.desc }}</div>
                <div class="card-refresh-btn" :style="{ visibility: t.refreshed ? 'hidden' : 'visible' }">
                  <el-button size="small" round @click.stop="doMidRefresh(idx)" :loading="midRefreshing === idx">🔄 换一张</el-button>
                </div>
              </template>
        <!-- 非八字世界的属性滑块分配区域 -->
        <template v-else>
                <div class="card-mystery">✦</div>
                <div class="card-mystery-text">点击翻牌</div>
              </template>
            </div>
          </div>
          <div class="step-actions" style="margin-top:20px">
            <el-button v-if="midDrawSelected" type="primary" size="large" round @click="midDrawVisible = false">继续人生</el-button>
            <el-button v-if="!midDrawSelected && midDrawSelectedIdx >= 0" type="primary" size="large" round @click="doMidSelect(midDrawSelectedIdx)">确认选择</el-button>
          </div>
        </div>
      </div>

      <!-- 排行榜页面 -->
      <div v-if="step === 'leaderboard'" class="step-section step-leaderboard">
        <div class="section-title">人生排行榜</div>
        <div class="lb-filters">
          <el-radio-group v-model="leaderboardWorld" size="default" @change="onLeaderboardFilter">
            <el-radio-button value="">全部</el-radio-button>
            <el-radio-button value="modern">现代</el-radio-button>
            <el-radio-button value="xianxia">修仙</el-radio-button>
            <el-radio-button value="bazi">八字</el-radio-button>
          </el-radio-group>
          <el-radio-group v-model="leaderboardSort" size="default" @change="onLeaderboardFilter" style="margin-left:8px">
            <el-radio-button value="score">评分</el-radio-button>
            <el-radio-button value="age">寿命</el-radio-button>
          </el-radio-group>
        </div>
          <!-- 排行榜加载中 -->
          <div v-if="leaderboardLoading" class="loading-box">
          <el-icon class="loading-icon" :size="20"><Loading /></el-icon><span>加载中...</span>
          </div>
          <!-- 排行榜无数据提示 -->
          <div v-else-if="leaderboardData.length === 0" class="lb-empty">暂无数据，快来成为第一个吧！</div>
          <!-- 排行榜列表 -->
          <div v-else class="lb-list">
          <div v-for="(item, idx) in leaderboardData" :key="item.gameId" class="lb-item">
            <div class="lb-rank">{{ getRankIcon(idx) }}</div>
            <div class="lb-info">
              <div class="lb-header">
                <span class="lb-title">{{ item.nickname || item.endingTitleName || '无名之辈' }}</span>
                <el-tag size="small" :type="item.world === 'modern' ? '' : item.world === 'xianxia' ? 'warning' : 'info'">{{ WORLD_NAMES[item.world] }}</el-tag>
                <el-tag size="small" type="info">{{ item.gender }}</el-tag>
              </div>
              <div class="lb-stats">
                <span class="lb-stat">享年<strong>{{ item.age }}岁</strong></span>
                <span class="lb-stat" v-if="item.attrs">金钱<strong>{{ item.attrs.money ?? 0 }}</strong></span>
                <span class="lb-talents" v-if="item.talents && item.talents.length">
                  <el-tag v-for="t in item.talents" :key="t.name" size="small" :type="t.rarity === 'epic' ? 'danger' : t.rarity === 'rare' ? 'warning' : 'info'">{{ t.name }}</el-tag>
                </span>
              </div>
            </div>
            <div class="lb-score">
              <span class="lb-score-num">{{ item.score || 0 }}</span>
              <span class="lb-score-label">分</span>
            </div>
          </div>
        </div>
        <div class="step-actions">
          <el-button size="large" round @click="step = 'world'" class="btn-back">返回</el-button>
        </div>
      </div>

      <!-- 结局展示页面 -->
      <div v-if="step === 'ending'" class="step-section step-ending">
        <div class="ending-card">
          <div class="ending-icon">🏆</div>
          <!-- 结局加载中 -->
          <div v-if="endingLoading" class="ending-loading">
            <div class="loading-box" style="flex-direction:column; padding:40px 0;">
              <el-icon class="loading-icon" :size="32"><Loading /></el-icon><span style="margin-top:16px">AI正在总结你的一生...</span>
            </div>
          </div>
          <template v-else>
            <div class="ending-title">{{ ending.ending?.title || '人生落幕' }}</div>
            <div class="ending-name">"{{ ending.ending?.title_name || '' }}"</div>
            <div class="ending-score"><span class="score-num">{{ ending.ending?.score || 0 }}</span><span class="score-unit">分</span></div>
            <div class="ending-section">
              <div class="panel-title">最终属性</div>
              <div class="final-attrs">
                <div v-for="(item, key) in currentAttrConfig" :key="key" class="fa-item">
                  <span class="fa-emoji">{{ item.emoji }}</span><span class="fa-label">{{ item.label }}</span><span class="fa-value">{{ ending.finalAttrs?.[key] || 0 }}</span>
                </div>
                <div v-if="ending.finalAttrs?.money !== undefined" class="fa-item">
                  <span class="fa-emoji">💵</span><span class="fa-label">金钱</span><span class="fa-value">{{ ending.finalAttrs?.money ?? 0 }}</span>
                </div>
              </div>
            </div>
            <div v-if="decisionTimeline.length" class="ending-section">
              <div class="panel-title">人生抉择</div>
              <div class="timeline-list compact">
                <div v-for="(t, idx) in decisionTimeline" :key="idx" class="timeline-item">
                  <div class="tl-age">{{ t.age }}岁</div><div class="tl-event">{{ t.event }}</div>
                </div>
              </div>
            </div>
            <div class="ending-section" v-if="ending.ending?.summary">
              <div class="panel-title">AI点评</div>
              <div class="ending-summary">{{ ending.ending.summary }}</div>
              <div class="ending-personality" v-if="ending.ending.personality_analysis">
                <strong>性格分析：</strong>{{ ending.ending.personality_analysis }}
              </div>
            </div>
          </template>
          <div class="step-actions">
            <el-button type="primary" size="large" round @click="startOver" class="btn-main">再来一次</el-button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
/**
 * LifeSimulator 组件逻辑
 * 管理人生模拟器的完整游戏流程、状态和交互
 */
import { ref, computed, reactive, nextTick, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import {
  lifeDrawTalents, lifeRefreshTalent, lifeMidGameDraw, lifeMidGameSelect,
  lifeCreateGame, lifeChoose, lifeFinish, lifeRestart, getLeaderboard,
  checkIpGame, continueGame,
} from '../api'

// ===== 八字与世界观常量 =====
const tianGan = ['甲','乙','丙','丁','戊','己','庚','辛','壬','癸']
const diZhi = ['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥']
const baziLabels = ['年柱', '月柱', '日柱', '时柱']
const baziKeys = [
  { gan: 'yearGan', zhi: 'yearZhi' },
  { gan: 'monthGan', zhi: 'monthZhi' },
  { gan: 'dayGan', zhi: 'dayZhi' },
  { gan: 'hourGan', zhi: 'hourZhi' },
]

// ===== 世界配置 =====
const worlds = [
  { key: 'modern', name: '现代都市', icon: '🏙️', desc: '平凡世界，不凡人生' },
  { key: 'xianxia', name: '凡人修仙', icon: '⚔️', desc: '逆天改命，问道长生' },
  { key: 'bazi', name: '八字世界', icon: '☯️', desc: '天命所归，命由天定' },
]

const WORLD_NAMES = { modern: '现代都市', xianxia: '凡人修仙', bazi: '八字世界' }
// ===== 稀有度与天赋工具 =====
const rarityNames = { common: '普通', rare: '稀有', epic: '史诗', SS: '传说', S: '史诗', A: '稀有', B: '优良', C: '普通', D: '劣质' }
// 获取天赋稀有度中文名
function talentRarityText(t) { return rarityNames[t.rarity] || rarityNames[t.grade] || '普通' }
// 获取天赋标签颜色类型（用于 el-tag 的 type 属性）
function talentTagType(t) {
  const r = t.rarity || t.grade || 'C'
  if (['epic', 'SS', 'S'].includes(r)) return 'danger'
  if (['rare', 'A'].includes(r)) return 'warning'
  return 'info'
}

const STATUS_LABELS = {
  married: '已婚', divorced: '离异', single: '单身', in_love: '热恋',
  has_child: '有子女', pregnant: '怀孕', in_school: '在校', has_job: '在职',
  unemployed: '失业', retired: '退休', sick: '生病', injured: '受伤',
  dropped_out: '辍学', brave: '勇敢', bullied: '被霸凌', vocational: '职高',
  tired: '疲惫', gamer: '游戏迷', gamer_potential: '游戏天赋',
}

function statusTagLabel(tag) { return STATUS_LABELS[tag] || tag }

function statusTagType(tag) {
  if (['married', 'in_love', 'has_child', 'has_job', 'retired', 'brave'].includes(tag)) return 'success'
  if (['divorced', 'unemployed', 'dropped_out', 'sick', 'injured', 'bullied', 'tired'].includes(tag)) return 'danger'
  if (['pregnant', 'vocational', 'gamer'].includes(tag)) return 'warning'
  return 'info'
}

// ===== 属性配置 =====
// 现代世界属性：健康、家境、智慧、人缘、颜值
const modernAttrConfig = { health: { label: '健康', emoji: '❤️' }, wealth: { label: '家境', emoji: '💰' }, intelligence: { label: '智慧', emoji: '🧠' }, social: { label: '人缘', emoji: '🏠' }, appearance: { label: '颜值', emoji: '✨' } }
// 修仙世界属性：体质、战力、悟性、气运
const xianxiaAttrConfig = { health: { label: '体质', emoji: '💪' }, strength: { label: '战力', emoji: '⚔️' }, intelligence: { label: '悟性', emoji: '🔮' }, luck: { label: '气运', emoji: '🍀' } }
// 八字世界属性与现代世界相同
const baziAttrConfig = modernAttrConfig

// 所有属性的中文名映射（用于属性变化显示）
const allAttrLabels = { health: '健康', wealth: '家境', intelligence: '智慧', family: '亲情', social: '人缘', appearance: '颜值', money: '金钱', happiness: '幸福感', strength: '战力', luck: '气运' }

// ===== 计算属性 =====
// 根据当前选择的世界返回对应的属性配置（用于创建角色时的属性分配）
const attrConfig = computed(() => form.world === 'xianxia' ? xianxiaAttrConfig : modernAttrConfig)
// 根据当前游戏的世界返回对应的属性配置（用于游戏中属性栏展示）
const currentAttrConfig = computed(() => {
  if (!gameData.value.world) return modernAttrConfig
  if (gameData.value.world === 'xianxia') return xianxiaAttrConfig
  return baziAttrConfig
})
// 当前世界中文名
const currentWorldName = computed(() => WORLD_NAMES[gameData.value.world] || WORLD_NAMES[form.world] || '')
// 结局时间线，过滤掉平淡无奇的事件
const decisionTimeline = computed(() => {
  const plainPhrases = ['平平无奇', '波澜不惊', '平淡', '平凡', '岁月静好', '平稳', '中规中矩', '按部就班', '没有遇到', '日常修炼', '修为稳步', '潜心修炼', '闭关苦修', '灵力缓缓', '流年平稳', '命理无大波动', '运势平平', '流年无冲无合', '五行调和', '命局安稳']
  return (ending.value.timeline || []).filter(t => {
    if (!t.event) return false
    return !plainPhrases.some(p => t.event.includes(p))
  })
})
// 属性分配总点数：修仙世界12点，其他15点
const totalPoints = computed(() => form.world === 'xianxia' ? 12 : 15)
// 属性分配剩余点数
const remainingPoints = computed(() => {
  if (form.world === 'bazi') return 0
  return totalPoints.value - Object.values(form.attrs).reduce((a, b) => a + b, 0)
})
// 是否满足创建游戏的条件：性别必选，八字世界需完整八字，其他世界需点数用完
const canCreate = computed(() => {
  if (!form.gender) return false
  if (form.world === 'bazi') {
    return form.bazi.yearGan && form.bazi.yearZhi && form.bazi.monthGan && form.bazi.monthZhi && form.bazi.dayGan && form.bazi.dayZhi && form.bazi.hourGan && form.bazi.hourZhi
  }
  return remainingPoints.value === 0
})

// ===== 响应式状态 =====
const step = ref('world')
const form = reactive({
  world: '', gender: '男', nickname: '',
  attrs: { health: 0, wealth: 0, intelligence: 0, family: 0, appearance: 0 },
  bazi: { yearGan: '', yearZhi: '', monthGan: '', monthZhi: '', dayGan: '', dayZhi: '', hourGan: '', hourZhi: '' },
})
const drawnTalents = ref([])
const selectedTalent = ref(null)
const selectedIdx = ref(-1)
const drawRarity = ref('')
const drawNegative = ref(false)
const drawing = ref(false)
const creating = ref(false)
const restarting = ref(false)
const refreshingIdx = ref(-1)
const gameData = ref({ attrs: {}, talents: [], timeline: [], world: '', playerTags: [] })
const displayAttrs = ref({})
const displayPlayerTags = computed(() => (gameData.value.playerTags || []).filter(t => STATUS_LABELS[t]))
const attrsBeforeResponse = ref({})
const background = ref('')
const currentEvent = ref(null)
const lastResult = ref(null)
const choosing = ref(false)
const aiLoading = ref(false)
const gameStarted = ref(false)
const ending = ref({ ending: {}, finalAttrs: {}, timeline: [] })
const endingLoading = ref(false)
const feedRef = ref(null)
const feedItems = ref([])
const pendingItems = ref([])
const midDrawVisible = ref(false)
const midDrawAge = ref(0)
const midDrawCards = ref([])
const midDrawRarity = ref('')
const midDrawNegative = ref(false)
const midDrawSelected = ref(null)
const midDrawSelectedIdx = ref(-1)
const midRefreshing = ref(-1)
const streamText = ref('')
const streamShowing = ref(false)
const leaderboardData = ref([])
const leaderboardLoading = ref(false)
const leaderboardWorld = ref('')
const leaderboardSort = ref('score')
const typewriterText = ref('')
const typewriterIndex = ref(0)
const typewriterItem = ref(null)
const typewriterTimer = ref(null)
const gameFinishedButNotSummarized = ref(false)
const finishedGameData = ref(null)
const ongoingGame = ref(null)
const ipChecking = ref(false)

onMounted(async () => {
  ipChecking.value = true
  try {
    const res = await checkIpGame()
    if (res.code === 200 && res.data.hasOngoing) {
      ongoingGame.value = res.data.game
    }
  } catch (e) {}
  ipChecking.value = false
})

async function doContinueGame() {
  if (!ongoingGame.value) return
  const g = ongoingGame.value
  ongoingGame.value = null
  try {
    const res = await continueGame(g.gameId)
    if (res.code !== 200) return ElMessage.error(res.msg || '加载失败')
    const d = res.data
    gameData.value = {
      gameId: d.gameId, world: d.world, gender: d.gender,
      nickname: d.nickname || '', age: d.age, phase: d.phase,
      attrs: d.attrs || {}, talents: d.talents || [], bazi: d.bazi,
      isFinished: false, timeline: d.timeline || [],
      lifeState: d.lifeState || {}, categoryWeights: d.categoryWeights || {},
      midGameDraws: d.midGameDraws || {},
      playerTags: (d.lifeState && d.lifeState.player_tags) || d.playerTags || [],
    }
    displayAttrs.value = { ...(d.attrs || {}) }
    background.value = d.background || ''
    currentEvent.value = d.currentEvent || null
    step.value = 'playing'
    gameStarted.value = !!(d.timeline && d.timeline.length > 1)
    if (gameStarted.value) {
      for (const entry of (d.timeline || [])) {
        if (entry.event) {
          feedItems.value.push({ type: 'log', age: entry.age, text: entry.event, attrChange: entry.attrChange || {} })
        }
      }
      if (d.currentEvent) {
        feedItems.value.push({ type: 'event', event: d.currentEvent })
      }
      await nextTick()
      scrollFeed()
    } else if (d.background) {
      aiLoading.value = false
    } else if (d.phase === 'birth') {
      const initData = await initBackgroundStory(d.gameId)
      if (initData) {
        background.value = initData.background
        gameData.value.timeline = [{ age: 0, event: `出生：${initData.background?.substring(0, 80)}...` }]
        currentEvent.value = null
      }
    }
  } catch (e) {
    ElMessage.error('加载游戏失败')
  }
}

async function doAbandonGame() {
  if (!ongoingGame.value) return
  restarting.value = true
  try {
    await lifeRestart({ gameId: ongoingGame.value.gameId })
    ongoingGame.value = null
  } catch (e) { ElMessage.error('操作失败') }
  restarting.value = false
}

// ===== 工具与页面跳转函数 =====

// 随机生成中文昵称，根据性别选男名或女名
function randomNickname() {
  const surnames = ['张','李','王','刘','陈','杨','赵','黄','周','吴','徐','孙','胡','朱','高','林','何','郭','马','罗','梁','宋','郑','谢','韩','唐','冯','于','董','萧','程','曹','袁','邓','许','傅','沈','曾','彭','吕','苏','卢','蒋','蔡','贾','丁','魏','薛','叶','阎']
  const maleNames = ['小明','小华','小强','小刚','小军','子涵','梓轩','浩然','子豪','雨泽','思源','博文','天翔','明哲','志远','思远','嘉豪','宇航','宇轩','锦程','昊天','星辰','清风','长安','无忧','逍遥','墨白','俊杰','伟强','建国','志强','文博','天宇','浩宇','子墨','一凡','泽宇','晨阳']
  const femaleNames = ['小红','小美','小丽','小芳','小燕','欣怡','紫萱','雅琪','嘉怡','心怡','诗涵','若曦','若溪','晨曦','雨晴','可欣','佳琪','语嫣','清欢','秀英','芳华','静怡','婉婷','梦瑶','思琪','雪儿','月儿','小蝶','灵儿','紫薇','雅静','慧心','美玲','丽华']
  const names = form.gender === '女' ? femaleNames : maleNames
  form.nickname = surnames[Math.floor(Math.random() * surnames.length)] + names[Math.floor(Math.random() * names.length)]
}
// 跳转到天赋抽取步骤，重置相关状态
function goToTalents() { step.value = 'talents'; drawnTalents.value = []; selectedTalent.value = null; selectedIdx.value = -1; drawRarity.value = ''; drawNegative.value = false }
// 跳转到属性分配步骤，根据世界类型初始化属性字段
function goToAttrs() {
  if (form.world === 'xianxia') form.attrs = { health: 0, strength: 0, intelligence: 0, luck: 0 }
  else if (form.world === 'modern') form.attrs = { health: 0, wealth: 0, intelligence: 0, social: 0, appearance: 0 }
  step.value = 'attrs'
}
// 滑块拖动后修正属性值，确保总点数不超标
function clampAttrs(changedKey) { const keys = Object.keys(attrConfig.value); let total = keys.reduce((s, k) => s + form.attrs[k], 0); if (total <= totalPoints.value) return; if (changedKey && form.attrs[changedKey] > 0) { form.attrs[changedKey] -= (total - totalPoints.value); if (form.attrs[changedKey] < 0) form.attrs[changedKey] = 0 } }
function randomizeAttrs() {
  const keys = Object.keys(attrConfig.value)
  const total = totalPoints.value
  const result = {}
  keys.forEach(k => result[k] = 0)
  let remaining = total
  for (let i = 0; i < keys.length - 1; i++) {
    const max = Math.min(5, remaining)
    const val = Math.floor(Math.random() * (max + 1))
    result[keys[i]] = val
    remaining -= val
  }
  result[keys[keys.length - 1]] = Math.min(5, remaining)
  if (remaining > 5) {
    let overflow = remaining - 5
    result[keys[keys.length - 1]] = 5
    for (let i = 0; i < keys.length - 1 && overflow > 0; i++) {
      const canAdd = 5 - result[keys[i]]
      const add = Math.min(canAdd, overflow)
      result[keys[i]] += add
      overflow -= add
    }
  }
  keys.forEach(k => form.attrs[k] = result[k])
}
// 点击天赋卡：未翻牌则翻牌，已翻牌则选中
function handleCardClick(idx) { if (!drawnTalents.value[idx].revealed) drawnTalents.value[idx].revealed = true; else selectedIdx.value = idx }
// 确认选中天赋并跳转到属性分配
function handleRevealFate() { if (selectedIdx.value >= 0) { selectedTalent.value = { ...drawnTalents.value[selectedIdx.value] }; goToAttrs() } }
// ===== 天赋抽取相关 =====

// 抽取初始天赋卡牌，调用后端接口获取一组天赋卡
async function doDrawTalents() {
  drawing.value = true
  try {
    const res = await lifeDrawTalents({ world: form.world })
    if (res.code === 200) { drawRarity.value = res.data.rarity; drawNegative.value = !!res.data.negative; drawnTalents.value = res.data.cards.map(t => ({ ...t, rarity: t.grade || t.rarity, revealed: false, refreshed: false })); selectedTalent.value = null }
    else ElMessage.warning(res.msg || '抽取失败')
  } catch (e) { ElMessage.error('抽取失败') }
  drawing.value = false
}

// 刷新（换一张）指定位置的天赋卡，排除已有天赋名
async function refreshCard(idx) {
  refreshingIdx.value = idx
  try {
    const excludeNames = drawnTalents.value.map(t => t.name)
    const res = await lifeRefreshTalent({ world: form.world, rarity: drawRarity.value, excludeNames, isNegative: drawNegative.value })
    if (res.code === 200) drawnTalents.value[idx] = { ...res.data.card, rarity: res.data.card.grade || res.data.card.rarity, revealed: true, refreshed: true }
    else ElMessage.warning(res.msg || '刷新失败')
  } catch (e) { ElMessage.error('刷新失败') }
  refreshingIdx.value = -1
}

// ===== 游戏创建与初始化 =====

// 流式获取AI生成的身世背景，返回 background 数据，失败返回 null
async function initBackgroundStory(gameId) {
  aiLoading.value = true; background.value = ''; streamText.value = ''; streamShowing.value = false
  try {
    const resp = await fetch('/api/life/init-story?stream=1', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ gameId }) })
    if (!resp.ok) { const err = await resp.json().catch(() => ({})); ElMessage.error(err.msg || '初始化失败'); aiLoading.value = false; return null }
    const contentType = resp.headers.get('content-type') || ''
    let initData = null
    if (contentType.includes('text/event-stream')) {
      const reader = resp.body.getReader(); const decoder = new TextDecoder(); let buffer = ''
      while (true) {
        const { done, value } = await reader.read(); if (done) break; buffer += decoder.decode(value, { stream: true })
        const parts = buffer.split('\n\n'); buffer = parts.pop() || ''
        for (const part of parts) {
          const lines = part.split('\n'); let event = '', dataStr = ''
          for (const line of lines) { if (line.startsWith('event:')) event = line.slice(6).trim(); else if (line.startsWith('data:')) dataStr = line.slice(5).trim() }
          if (event === 'chunk' && dataStr) { try { const parsed = JSON.parse(dataStr); streamText.value += parsed.text || ''; streamShowing.value = true } catch (e) {} }
          else if (event === 'result' && dataStr) { try { initData = JSON.parse(dataStr) } catch (e) {} }
          else if (event === 'error' && dataStr) { try { ElMessage.error(JSON.parse(dataStr).msg || 'AI生成失败') } catch (e) {} }
        }
      }
    } else { const json = await resp.json(); initData = json.code === 200 ? json.data : null }
    streamShowing.value = false; aiLoading.value = false
    return initData
  } catch (e) { ElMessage.error('初始化失败'); aiLoading.value = false; return null }
}

// 创建游戏并初始化故事：提交角色信息→创建游戏→流式获取初始故事
async function createAndEnter() {
  if (!form.nickname) randomNickname()
  creating.value = true
  try {
    const data = { world: form.world, gender: form.gender, nickname: form.nickname, talents: selectedTalent.value ? [{ name: selectedTalent.value.name, grade: selectedTalent.value.grade || selectedTalent.value.rarity, rarity: selectedTalent.value.grade || selectedTalent.value.rarity, desc: selectedTalent.value.desc, effect: selectedTalent.value.effect || {}, negative: selectedTalent.value.negative }] : [], mainline: '' }
    if (form.world === 'bazi') data.bazi = { ...form.bazi }
    else data.attrs = { ...form.attrs }
    const res = await lifeCreateGame(data)
    if (res.code !== 200) { ElMessage.error(res.msg || '创建失败'); creating.value = false; return }
    gameData.value = res.data; displayAttrs.value = { ...res.data.attrs }; step.value = 'playing'; gameStarted.value = false
    const initData = await initBackgroundStory(res.data.gameId)
    if (initData) { background.value = initData.background; gameData.value.timeline = [{ age: 0, event: `出生：${initData.background?.substring(0, 80)}...` }]; currentEvent.value = null }
  } catch (e) { ElMessage.error('创建失败'); aiLoading.value = false }
  creating.value = false
}

// ===== 游戏进行与选择 =====

// 开始游戏（点击背景故事后触发），发送 start 选择并处理结果
async function startGame() {
  choosing.value = true
  try {
    const prevLen = (gameData.value.timeline || []).length
    const res = await lifeChoose({ gameId: gameData.value.gameId, choiceId: 'start' })
    if (res.code === 200) {
      gameStarted.value = true; lastResult.value = res.data; attrsBeforeResponse.value = { ...displayAttrs.value }; gameData.value.attrs = res.data.attrs; gameData.value.age = res.data.age; gameData.value.timeline = res.data.timeline || gameData.value.timeline
      if (res.data.playerTags) gameData.value.playerTags = res.data.playerTags
      if (res.data.isFinished) { currentEvent.value = null; step.value = 'ending'; ending.value = { finalAttrs: res.data.attrs, timeline: gameData.value.timeline, ending: {} }; endingLoading.value = true; try { const finRes = await lifeFinish({ gameId: gameData.value.gameId }); if (finRes.code === 200) ending.value = finRes.data } catch (e) {} endingLoading.value = false }
      else {         feedItems.value.push({ type: 'log', age: -1, text: `出生：${background.value}`, attrChange: {} }); buildPendingItems(res.data, prevLen); revealNext() }
    } else ElMessage.error(res.msg || '启动失败')
  } catch (e) { ElMessage.error('启动失败：' + (e.message || '网络错误')) }
  choosing.value = false
}

// 做出人生选择：发送选择请求（支持流式响应），处理结果并更新动态
async function doChoose(choiceId) {
  const lastEventItem = [...feedItems.value].reverse().find(i => i.type === 'event')
  const choiceText = lastEventItem?.event?.choices?.find(c => c.id === choiceId)?.text || choiceId
  feedItems.value.push({ type: 'choice', text: choiceText, age: lastEventItem?.event?.age || gameData.value.age }); scrollFeed()
  choosing.value = true; streamText.value = ''; streamShowing.value = false
  try {
    const prevLen = gameData.value.timeline.length
    const resp = await fetch('/api/life/choose?stream=1', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ gameId: gameData.value.gameId, choiceId }) })
    if (!resp.ok) { const err = await resp.json().catch(() => ({})); ElMessage.error(err.msg || '选择失败'); choosing.value = false; return }
    const contentType = resp.headers.get('content-type') || ''
    let resData = null
    if (contentType.includes('text/event-stream')) {
      const reader = resp.body.getReader(); const decoder = new TextDecoder(); let buffer = ''
      while (true) {
        const { done, value } = await reader.read(); if (done) break; buffer += decoder.decode(value, { stream: true })
        const parts = buffer.split('\n\n'); buffer = parts.pop() || ''
        for (const part of parts) {
          const lines = part.split('\n'); let event = '', data = ''
          for (const line of lines) { if (line.startsWith('event:')) event = line.slice(6).trim(); else if (line.startsWith('data:')) data = line.slice(5).trim() }
          if (event === 'chunk' && data) { try { const parsed = JSON.parse(data); streamText.value += parsed.text || ''; streamShowing.value = true } catch (e) {} }
          else if (event === 'result' && data) { try { resData = JSON.parse(data) } catch (e) {} }
          else if (event === 'error' && data) { try { ElMessage.error(JSON.parse(data).msg || 'AI生成失败') } catch (e) {} }
        }
      }
    } else { resData = await resp.json() }
    streamShowing.value = false; if (!resData) { choosing.value = false; return }
    lastResult.value = resData; attrsBeforeResponse.value = { ...displayAttrs.value }; displayAttrs.value = { ...displayAttrs.value }; gameData.value.attrs = resData.attrs; gameData.value.age = resData.age; gameData.value.timeline = resData.timeline || gameData.value.timeline
    if (resData.playerTags) gameData.value.playerTags = resData.playerTags
    if (resData.isFinished) {
      gameData.value.isFinished = true; currentEvent.value = null
      buildPendingItems(resData, prevLen); revealAll()
      displayAttrs.value = { ...resData.attrs }
      gameFinishedButNotSummarized.value = true
      finishedGameData.value = { finalAttrs: resData.attrs, timeline: gameData.value.timeline }
      feedItems.value.push({ type: 'death_hint', text: '点击任意处查看人生总结...' })
      scrollFeed()
    } else if (resData.shouldDrawTalent) { buildPendingItems(resData, prevLen); revealAll(); choosing.value = false; await triggerMidDraw(resData.shouldDrawTalent) }
    else { buildPendingItems(resData, prevLen); revealNext() }
  } catch (e) { ElMessage.error('请求失败') }
  choosing.value = false
}

// ===== 游戏中途抽天赋 =====

// 触发中途天赋抽取，获取天赋卡牌并显示弹窗
async function triggerMidDraw(age) {
  feedItems.value.push({ type: 'log', age, text: `命运之门开启，${age}岁的你迎来了新的机遇...`, attrChange: {} })
  scrollFeed()
  await new Promise(r => setTimeout(r, 800))
  const res = await lifeMidGameDraw({ gameId: gameData.value.gameId, age })
  if (res && res.code === 200) { midDrawAge.value = age; midDrawRarity.value = res.data.rarity; midDrawNegative.value = !!res.data.negative; midDrawCards.value = res.data.cards.map(t => ({ ...t, rarity: t.grade || t.rarity, revealed: false, refreshed: false })); midDrawSelected.value = null; midDrawSelectedIdx.value = -1; midDrawVisible.value = true }
}

// 中途抽天赋时刷新（换一张）指定卡牌
async function doMidRefresh(idx) {
  midRefreshing.value = idx
  try { const excludeNames = midDrawCards.value.map(t => t.name); const res = await lifeRefreshTalent({ world: gameData.value.world, rarity: midDrawRarity.value, excludeNames, isNegative: midDrawNegative.value }); if (res.code === 200) midDrawCards.value[idx] = { ...res.data.card, rarity: res.data.card.grade || res.data.card.rarity, revealed: true, refreshed: true }; else ElMessage.warning(res.msg || '刷新失败') } catch (e) { ElMessage.error('刷新失败') }
  midRefreshing.value = -1
}

// 中途抽天赋时确认选择，提交天赋并更新角色天赋列表
async function doMidSelect(idx) {
  const talent = midDrawCards.value[idx]
  try { const res = await lifeMidGameSelect({ gameId: gameData.value.gameId, age: midDrawAge.value, talent: { name: talent.name, grade: talent.grade || talent.rarity, rarity: talent.grade || talent.rarity, desc: talent.desc, effect: talent.effect || {}, negative: talent.negative } }); if (res.code === 200) { midDrawSelected.value = talent; gameData.value.talents = res.data.talents; gameData.value.attrs = res.data.attrs; displayAttrs.value = { ...res.data.attrs } } else ElMessage.warning(res.msg || '选择失败')   } catch (e) { ElMessage.error('选择失败') }
}

// ===== 游戏重启与重置 =====

// 重新开始游戏（游戏进行中点击重新开始），调用后端重启接口
async function doRestart() {
  restarting.value = true
  try { const res = await lifeRestart({ gameId: gameData.value.gameId }); if (res.code === 200) { step.value = 'world'; resetForm(); ongoingGame.value = null } else ElMessage.error(res.msg) } catch (e) { ElMessage.error('重启失败') }
  restarting.value = false
}

// 结局页面"再来一次"，重置所有状态回到世界选择
async function startOver() {
  step.value = 'world'; resetForm()
  ipChecking.value = true
  try {
    const res = await checkIpGame()
    if (res.code === 200 && res.data.hasOngoing) ongoingGame.value = res.data.game
  } catch (e) {}
  ipChecking.value = false
}
// 重置表单及所有游戏状态到初始值
function resetForm() {
  form.world = ''; form.gender = '男'; form.nickname = form.nickname; form.attrs = { health: 0, wealth: 0, intelligence: 0, family: 0, appearance: 0 }; form.bazi = { yearGan: '', yearZhi: '', monthGan: '', monthZhi: '', dayGan: '', dayZhi: '', hourGan: '', hourZhi: '' }
  drawnTalents.value = []; selectedTalent.value = null; selectedIdx.value = -1; drawRarity.value = ''; gameData.value = { attrs: {}, talents: [], timeline: [], world: '', playerTags: [] }; displayAttrs.value = {}; attrsBeforeResponse.value = {}; background.value = ''; currentEvent.value = null; lastResult.value = null; ending.value = { ending: {}, finalAttrs: {}, timeline: [] }; gameStarted.value = false; feedItems.value = []; pendingItems.value = []; gameFinishedButNotSummarized.value = false; finishedGameData.value = null; ongoingGame.value = null
}

// ===== 动态消息与打字机效果 =====

// 根据后端响应构建待显示的消息队列（时间线条目 + 偶遇 + 事件）
function buildPendingItems(data, prevLen) {
  const items = []; const newEntries = (data.timeline || []).slice(prevLen)
  const plainPhrases = ['平淡的一年', '生活费', '时光飞逝', '悄然流逝']
  for (const entry of newEntries) {
    const text = entry.event || ''
    if (!text) continue
    if (data.isFinished || data.nextEvent === null) {
      if (plainPhrases.some(p => text.includes(p))) continue
    }
    items.push({ type: 'log', age: entry.age, text, attrChange: entry.attrChange || {} })
  }
  if (data.encounter) items.push({ type: 'encounter', encounter: data.encounter })
  if (data.nextEvent) items.push({ type: 'event', event: data.nextEvent })
  pendingItems.value = items
}

// 一次性揭示所有待显示消息（游戏结束时使用），直接更新属性和消息列表
function revealAll() {
  while (pendingItems.value.length > 0) {
    const item = pendingItems.value.shift()
    if (item.type === 'log') {
      const changes = item.attrChange || {}
      const updated = { ...displayAttrs.value }
      for (const [k, v] of Object.entries(changes)) {
        if (v === 0) continue
        updated[k] = (updated[k] ?? 0) + v
        if (k !== 'money') updated[k] = Math.max(0, updated[k])
      }
      for (const k of Object.keys(gameData.value.attrs)) {
        if (updated[k] === undefined) updated[k] = gameData.value.attrs[k]
      }
      displayAttrs.value = updated
    }
    feedItems.value.push(item)
  }
  displayAttrs.value = { ...gameData.value.attrs }
  scrollFeed()
}

// 逐条揭示下一条待显示消息，对长文本启用打字机效果
function revealNext() { 
  if (pendingItems.value.length === 0) return; 
  const item = pendingItems.value.shift(); 

  if (item.type === 'log') {
    const changes = item.attrChange || {};
    const updated = { ...displayAttrs.value };
    for (const [k, v] of Object.entries(changes)) {
      if (v === 0) continue;
      const base = updated[k] ?? 0;
      updated[k] = k === 'money' ? (base + v) : Math.max(0, base + v);
    }
    for (const k of Object.keys(gameData.value.attrs)) {
      if (updated[k] === undefined) updated[k] = gameData.value.attrs[k];
    }
    displayAttrs.value = updated;
  }
  
  if (item.type === 'log' && item.text && item.text.length > 10) {
    typewriterItem.value = item;
    typewriterText.value = '';
    typewriterIndex.value = 0;
    feedItems.value.push({...item, text: '', typewriting: true}); 
    scrollFeed();
    startTypewriter();
  } else {
    feedItems.value.push(item); 
    scrollFeed();
    if (item.type === 'encounter' || (item.type === 'log' && item.text && item.text.length <= 10)) {
      setTimeout(() => revealNext(), 300);
    }
  }
}

// 启动打字机定时器，逐字显示文本
function startTypewriter() {
  if (typewriterTimer.value) clearInterval(typewriterTimer.value);
  typewriterTimer.value = setInterval(() => {
    if (typewriterIndex.value < typewriterItem.value.text.length) {
      typewriterText.value += typewriterItem.value.text[typewriterIndex.value];
      typewriterIndex.value++;
      const lastItem = feedItems.value[feedItems.value.length - 1];
      if (lastItem && lastItem.typewriting) {
        lastItem.text = typewriterText.value;
      }
      scrollFeed();
    } else {
      clearInterval(typewriterTimer.value);
      typewriterTimer.value = null;
      const lastItem = feedItems.value[feedItems.value.length - 1];
      if (lastItem && lastItem.typewriting) {
        lastItem.text = typewriterItem.value.text;
        lastItem.typewriting = false;
      }
      typewriterItem.value = null;
    }
  }, 30);
}

// 点击消息区域：如果正在打字则直接完成，否则揭示下一条待显示消息
function onFeedClick() { 
  if (typewriterTimer.value) {
    clearInterval(typewriterTimer.value);
    typewriterTimer.value = null;
    const lastItem = feedItems.value[feedItems.value.length - 1];
    if (lastItem && lastItem.typewriting) {
      lastItem.text = typewriterItem.value.text;
      lastItem.typewriting = false;
    }
    typewriterItem.value = null;
    return;
  }
  if (gameFinishedButNotSummarized.value) {
    gameFinishedButNotSummarized.value = false
    step.value = 'ending'
    ending.value = { ...finishedGameData.value, ending: {} }
    endingLoading.value = true
    lifeFinish({ gameId: gameData.value.gameId }).then(finRes => {
      if (finRes.code === 200) ending.value = finRes.data
    }).catch(() => {}).finally(() => { endingLoading.value = false })
    return
  }
  if (pendingItems.value.length > 0 && !choosing.value) revealNext() 
}
// 滚动消息列表到底部
function scrollFeed() { nextTick(() => { const el = feedRef.value; if (el) el.scrollTop = el.scrollHeight }) }

// ===== 排行榜 =====

// 跳转到排行榜页面并加载数据
async function goToLeaderboard() {
  step.value = 'leaderboard'
  await fetchLeaderboard()
}

// 请求排行榜数据，支持按世界和排序方式筛选
async function fetchLeaderboard() {
  leaderboardLoading.value = true
  try {
    const params = { sort: leaderboardSort.value }
    if (leaderboardWorld.value) params.world = leaderboardWorld.value
    const res = await getLeaderboard(params)
    if (res.code === 200) leaderboardData.value = res.data.list
  } catch (e) { ElMessage.error('获取排行榜失败') }
  leaderboardLoading.value = false
}

// 排行榜筛选条件变更时重新加载数据
function onLeaderboardFilter() { fetchLeaderboard() }

// 根据排名返回对应图标（前三名用奖牌 emoji）
function getRankIcon(idx) {
  if (idx === 0) return '🥇'
  if (idx === 1) return '🥈'
  if (idx === 2) return '🥉'
  return `${idx + 1}`
}
</script>

<style scoped>
.life-page { min-height: 100vh; height: 100%; background: linear-gradient(135deg, #f8fafc 0%, #eef2ff 50%, #e0e7ff 100%); padding: 0; width: 100%; position: relative; font-family: 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', 'WenQuanYi Micro Hei', sans-serif; }
.life-page::before { content: ''; position: absolute; top: 0; left: 0; right: 0; bottom: 0; background: url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%236366f1' fill-opacity='0.03'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E"); pointer-events: none; }
.life-container { max-width: 960px; margin: 0 auto; padding: 36px 32px; display: flex; align-items: flex-start; justify-content: center; position: relative; z-index: 1; }
.step-section { width: 460px; min-height: 900px; text-align: center; padding-top: 0; box-sizing: border-box; border: 1px solid #e2e8f0; border-radius: 20px; background: #fff; padding: 32px 24px; position: relative; display: flex; flex-direction: column; box-shadow: 0 4px 24px rgba(0,0,0,0.04); }
.step-section .step-actions { margin-top: auto; }
.section-title { font-size: 28px; font-weight: 800; color: #1e293b; margin-bottom: 16px; letter-spacing: 1px; }
.section-desc { font-size: 15px; color: #94a3b8; margin-bottom: 32px; line-height: 1.6; }
.ongoing-panel { background: linear-gradient(135deg, #f5f3ff, #ede9fe); border-radius: 16px; padding: 24px 20px; margin-bottom: 24px; border: 1.5px solid #c7d2fe; }
.ongoing-title { font-size: 16px; font-weight: 700; color: #4338ca; margin-bottom: 12px; }
.ongoing-info { display: flex; gap: 8px; justify-content: center; margin-bottom: 16px; flex-wrap: wrap; }
.ongoing-actions { display: flex; gap: 12px; justify-content: center; }
.nickname-row { display: flex; justify-content: center; margin-bottom: 24px; gap: 8px; }
.nickname-row :deep(.el-input__wrapper) { border-radius: 10px; }
.world-cards { display: grid; grid-template-columns: repeat(2, 180px); gap: 16px; justify-content: center; margin-bottom: 32px; }
.world-card { padding: 20px 12px; border-radius: 14px; background: #fff; border: 2px solid #f1f5f9; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 2px 8px rgba(0,0,0,0.04); box-sizing: border-box; }
.world-card:hover { border-color: #a5b4fc; transform: translateY(-4px); box-shadow: 0 12px 28px rgba(99,102,241,0.15); }
.world-card.selected { border-color: #6366f1; background: linear-gradient(135deg, #f5f3ff, #ede9fe); box-shadow: 0 12px 28px rgba(99,102,241,0.2); transform: translateY(-2px); }
.world-icon { font-size: 36px; margin-bottom: 8px; }
.world-name { font-size: 16px; font-weight: 700; color: #1e293b; margin-bottom: 4px; }
.world-desc { font-size: 12px; color: #94a3b8; }
.step-actions { display: flex; gap: 12px; justify-content: center; margin-top: 48px; }
.btn-main { min-width: 160px; background: linear-gradient(135deg, #6366f1, #4f46e5) !important; border: none !important; font-weight: 600; font-size: 15px; padding: 12px 28px; box-shadow: 0 4px 16px rgba(99,102,241,0.3); transition: all 0.3s; letter-spacing: 0.5px; }
.btn-back { min-width: 160px; background: #fff !important; border: 1.5px solid #e2e8f0 !important; font-weight: 600; font-size: 15px; padding: 12px 28px; box-shadow: 0 2px 8px rgba(0,0,0,0.04); transition: all 0.3s; color: #64748b; }
.btn-main:hover { transform: translateY(-2px); box-shadow: 0 8px 24px rgba(99,102,241,0.4); }
.btn-back:hover { border-color: #a5b4fc !important; color: #6366f1 !important; }
.btn-main:disabled { opacity: 0.5; transform: none; box-shadow: none; }
.talent-list { display: flex; flex-direction: column; gap: 30px; margin: 20px 0; flex: 1; }
.talent-card-item { padding: 16px 20px; border-radius: 14px; border: 2px solid #e2e8f0; background: #fff; cursor: pointer; transition: all 0.3s; text-align: center; position: relative; height: 150px; display: flex; flex-direction: column; align-items: center; justify-content: center; box-sizing: border-box; overflow: hidden; }
.talent-card-item.revealed { background: #fff; }
.talent-card-item.selected { box-shadow: 0 4px 16px rgba(99,102,241,0.2); transform: translateY(-2px); }
.talent-card-item:not(.revealed) { background: linear-gradient(135deg, #f5f3ff, #ede9fe); border-color: #c4b5fd; }
.talent-card-item:not(.revealed):hover { transform: translateY(-2px); box-shadow: 0 8px 20px rgba(99,102,241,0.15); border-color: #a78bfa; }
.talent-card-item:not(.revealed)::before { content: ''; position: absolute; top: -50%; left: -50%; width: 200%; height: 200%; background: radial-gradient(circle, rgba(139,92,246,0.08) 0%, transparent 60%); animation: card-glow 3s ease-in-out infinite; pointer-events: none; }
@keyframes card-glow { 0%, 100% { transform: translate(0, 0); } 50% { transform: translate(10%, 10%); } }
.talent-card-item .card-mystery { font-size: 28px; margin-bottom: 6px; color: #6366f1; animation: icon-float 2s ease-in-out infinite; }
.talent-card-item .card-mystery-text { font-size: 13px; color: #8b5cf6; letter-spacing: 2px; }
@keyframes icon-float { 0%, 100% { transform: translateY(0) scale(1); } 50% { transform: translateY(-4px) scale(1.1); } }
.talent-card-item.revealed.common, .talent-card-item.revealed.D { border-color: #94a3b8; background: linear-gradient(135deg, #f8fafc, #f1f5f9); }
.talent-card-item.revealed.rare, .talent-card-item.revealed.A { border-color: #f59e0b; background: linear-gradient(135deg, #fffbeb, #fef3c7); box-shadow: 0 0 20px rgba(245,158,11,0.15); }
.talent-card-item.revealed.rare::before, .talent-card-item.revealed.A::before { content: ''; position: absolute; top: 0; left: -100%; width: 300%; height: 100%; background: linear-gradient(90deg, transparent, rgba(255,215,0,0.1), rgba(255,255,255,0.2), rgba(255,215,0,0.1), transparent); animation: flow-light 3s linear infinite; pointer-events: none; }
.talent-card-item.revealed.epic, .talent-card-item.revealed.S { border-color: #a855f7; background: linear-gradient(135deg, #fdf4ff, #fae8ff, #f5f3ff, #ede9fe, #fdf4ff); background-size: 200% 200%; animation: epic-bg 4s ease infinite; box-shadow: 0 0 24px rgba(168,85,247,0.2); }
.talent-card-item.revealed.epic::before, .talent-card-item.revealed.S::before { content: ''; position: absolute; top: 0; left: -100%; width: 300%; height: 100%; background: linear-gradient(90deg, transparent, rgba(168,85,247,0.1), rgba(236,72,153,0.15), rgba(168,85,247,0.1), transparent); animation: flow-light 2.5s linear infinite; pointer-events: none; }
.talent-card-item.revealed.SS { border-color: #f59e0b; background: linear-gradient(135deg, #fffbeb, #fef3c7, #fff7ed, #fef3c7, #fffbeb); background-size: 200% 200%; animation: epic-bg 3s ease infinite; box-shadow: 0 0 32px rgba(245,158,11,0.3), 0 0 16px rgba(255,215,0,0.2); }
.talent-card-item.revealed.SS::before { content: ''; position: absolute; top: 0; left: -100%; width: 300%; height: 100%; background: linear-gradient(90deg, transparent, rgba(255,215,0,0.15), rgba(255,255,255,0.3), rgba(255,215,0,0.15), transparent); animation: flow-light 2s linear infinite; pointer-events: none; }
.talent-card-item.revealed.B { border-color: #6366f1; background: linear-gradient(135deg, #f5f3ff, #eef2ff); }
.talent-card-item.revealed.neg-common, .talent-card-item.revealed.neg-D, .talent-card-item.revealed.neg-C { border-color: #ef4444; background: linear-gradient(135deg, #fef2f2, #fecaca); }
.talent-card-item.revealed.neg-rare, .talent-card-item.revealed.neg-B, .talent-card-item.revealed.neg-A { border-color: #dc2626; background: linear-gradient(135deg, #fef2f2, #fee2e2); box-shadow: 0 0 20px rgba(220,38,38,0.15); }
.talent-card-item.revealed.neg-rare::before, .talent-card-item.revealed.neg-B::before, .talent-card-item.revealed.neg-A::before { content: ''; position: absolute; top: 0; left: -100%; width: 300%; height: 100%; background: linear-gradient(90deg, transparent, rgba(220,38,38,0.1), rgba(255,215,0,0.1), rgba(220,38,38,0.1), transparent); animation: flow-light 3s linear infinite; pointer-events: none; }
.talent-card-item.revealed.neg-epic, .talent-card-item.revealed.neg-S { border-color: #991b1b; background: linear-gradient(135deg, #1a0000, #450a0a, #5c1010, #450a0a, #1a0000); background-size: 200% 200%; animation: epic-bg 4s ease infinite; box-shadow: 0 0 30px rgba(153,27,27,0.3); }
.talent-card-item.revealed.neg-epic::before, .talent-card-item.revealed.neg-S::before { content: ''; position: absolute; top: 0; left: -100%; width: 300%; height: 100%; background: linear-gradient(90deg, transparent, rgba(239,68,68,0.15), rgba(255,215,0,0.08), rgba(239,68,68,0.15), transparent); animation: flow-light 2.5s linear infinite; pointer-events: none; }
.talent-card-item.revealed.neg-SS { border-color: #7f1d1d; background: linear-gradient(135deg, #1a0000, #2d0505, #450a0a, #2d0505, #1a0000); background-size: 200% 200%; animation: epic-bg 3s ease infinite; box-shadow: 0 0 36px rgba(127,29,29,0.4), 0 0 12px rgba(220,38,38,0.2); }
.talent-card-item.revealed.neg-SS::before { content: ''; position: absolute; top: 0; left: -100%; width: 300%; height: 100%; background: linear-gradient(90deg, transparent, rgba(220,38,38,0.2), rgba(255,215,0,0.1), rgba(220,38,38,0.2), transparent); animation: flow-light 2s linear infinite; pointer-events: none; }
.talent-card-item.revealed.neg-epic .talent-name, .talent-card-item.revealed.neg-S .talent-name, .talent-card-item.revealed.neg-SS .talent-name { color: #fca5a5; }
.talent-card-item.revealed.neg-epic .talent-desc, .talent-card-item.revealed.neg-S .talent-desc, .talent-card-item.revealed.neg-SS .talent-desc { color: #fecaca; }
.talent-card-item.revealed.neg-epic .talent-rarity-tag, .talent-card-item.revealed.neg-S .talent-rarity-tag, .talent-card-item.revealed.neg-SS .talent-rarity-tag { background: linear-gradient(135deg, #dc2626, #991b1b); color: #fff; }
.talent-card-item.revealed { animation: card-reveal 0.4s ease; }
@keyframes card-reveal { from { transform: scale(0.95); opacity: 0; } to { transform: scale(1); opacity: 1; } }
.talent-result { margin: 24px 0; flex: 1; display: flex; align-items: center; justify-content: center; }
.talent-card-final { padding: 24px; border-radius: 14px; text-align: center; width: 100%; box-sizing: border-box; }
.draw-hint { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; color: #94a3b8; }
.draw-hint-icon { font-size: 48px; margin-bottom: 12px; }
.draw-hint p { font-size: 16px; margin: 0; }
.talent-card-flip { width: 200px; height: 280px; perspective: 1000px; cursor: pointer; position: relative; border-radius: 20px; transform-style: preserve-3d; transition: box-shadow 0.4s cubic-bezier(0.4, 0, 0.2, 1), transform 0.4s cubic-bezier(0.4, 0, 0.2, 1); }
.talent-card-flip .tc-front, .talent-card-flip .tc-back { width: 100%; height: 100%; border-radius: 20px; display: flex; flex-direction: column; backface-visibility: hidden; position: absolute; top: 0; left: 0; transition: transform 0.8s cubic-bezier(0.4, 0, 0.2, 1); box-sizing: border-box; overflow: hidden; transform-style: flat; }
.talent-card-flip .tc-back .card-top { height: 25%; display: flex; align-items: center; justify-content: center; padding-top: 10px; }
.talent-card-flip .tc-back .card-middle { height: 50%; display: flex; align-items: center; justify-content: center; }
.talent-card-flip .tc-back .card-bottom { height: 25%; display: flex; align-items: flex-start; justify-content: center; padding: 0 12px 16px; }
.talent-card-flip .tc-front { background: linear-gradient(135deg, #1e1b4b 0%, #312e81 50%, #1e1b4b 100%); box-shadow: 0 8px 32px rgba(99,102,241,0.3); transform: rotateY(0deg); overflow: hidden; }
.talent-card-flip .tc-front::before { content: ''; position: absolute; top: -50%; left: -50%; width: 200%; height: 200%; background: radial-gradient(circle, rgba(99,102,241,0.2) 0%, transparent 60%); animation: front-glow 3s ease-in-out infinite; pointer-events: none; }
.talent-card-flip .tc-front::after { content: ''; position: absolute; inset: 8px; border: 2px solid rgba(255,255,255,0.15); border-radius: 14px; pointer-events: none; }
.talent-card-flip:not(.flipped) .tc-front:hover { box-shadow: 0 16px 48px rgba(99,102,241,0.5); transform: rotateY(0deg) translateY(-6px) scale(1.02); }
@keyframes front-glow { 0%, 100% { transform: translate(0, 0); opacity: 0.5; } 50% { transform: translate(5%, 5%); opacity: 1; } }
.card-icon-wrapper { position: relative; width: 100px; height: 100px; display: flex; align-items: center; justify-content: center; z-index: 1; }
.card-icon-main { font-size: 48px; color: #fff; text-shadow: 0 0 20px rgba(168,85,247,0.8), 0 0 40px rgba(99,102,241,0.4); animation: icon-pulse 2s ease-in-out infinite; z-index: 2; }
.card-icon-ring { position: absolute; width: 80px; height: 80px; border: 2px solid rgba(255,255,255,0.2); border-radius: 50%; animation: ring-rotate 8s linear infinite; }
.card-icon-ring::before { content: ''; position: absolute; top: -4px; left: 50%; width: 8px; height: 8px; background: #fff; border-radius: 50%; box-shadow: 0 0 10px rgba(255,255,255,0.8); }
.card-icon-ring.ring-2 { width: 100px; height: 100px; border-color: rgba(255,255,255,0.1); animation: ring-rotate 12s linear infinite reverse; }
@keyframes icon-pulse { 0%, 100% { transform: scale(1); opacity: 0.9; } 50% { transform: scale(1.1); opacity: 1; } }
@keyframes ring-rotate { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.talent-card-flip .tc-front .talent-back-text { color: rgba(255,255,255,0.9); font-size: 14px; margin-top: 24px; letter-spacing: 4px; font-weight: 600; text-shadow: 0 2px 4px rgba(0,0,0,0.3); z-index: 1; }
.talent-card-flip .tc-back { transform: rotateY(180deg); box-shadow: 0 4px 16px rgba(0,0,0,0.08); }
.talent-card-flip.flipped .tc-front { transform: rotateY(-180deg); }
.talent-card-flip.flipped .tc-back { transform: rotateY(0deg); }
.talent-card-wrapper:not(.selected):hover .talent-card-flip.flipped .tc-back { transform: rotateY(0deg) translateY(-8px) scale(1.02); box-shadow: 0 16px 48px rgba(0,0,0,0.15); }
.card-refresh-btn { margin-top: 8px; height: 28px; }
.card-refresh-btn .el-button { background: #f5f3ff !important; border-color: #c4b5fd !important; color: #6366f1 !important; font-weight: 600; }
.talent-rarity-tag { display: inline-block; font-size: 11px; font-weight: 600; letter-spacing: 1px; padding: 2px 8px; border-radius: 4px; margin-bottom: 8px; }
.talent-name { font-size: 18px; font-weight: 700; color: #1e293b; margin-bottom: 6px; }
.talent-desc { font-size: 13px; color: #64748b; line-height: 1.6; }
.talent-card-final .talent-rarity-tag { font-size: 13px; padding: 4px 12px; }
.talent-card-final .talent-name { font-size: 22px; margin-bottom: 10px; }
.talent-card-final .talent-desc { font-size: 15px; }
.talent-card-final.common, .talent-card-final.D, .talent-card-final.C { background: linear-gradient(135deg, #f1f5f9, #e2e8f0); border: 2px solid #94a3b8; }
.talent-card-final.rare, .talent-card-final.B, .talent-card-final.A { background: linear-gradient(135deg, #fef3c7, #fde68a); border: 2px solid #f59e0b; }
.talent-card-final.epic, .talent-card-final.S { background: linear-gradient(135deg, #ede9fe, #ddd6fe); border: 2px solid #8b5cf6; }
.talent-card-final.SS { background: linear-gradient(135deg, #fffbeb, #fef3c7, #fff7ed); border: 2px solid #f59e0b; box-shadow: 0 0 24px rgba(245,158,11,0.3); }
.talent-card-final.neg-common, .talent-card-final.neg-D, .talent-card-final.neg-C { background: linear-gradient(135deg, #fef2f2, #fecaca); border: 2px solid #ef4444; }
.talent-card-final.neg-rare, .talent-card-final.neg-B, .talent-card-final.neg-A { background: linear-gradient(135deg, #fef2f2, #fca5a5); border: 2px solid #dc2626; }
.talent-card-final.neg-epic, .talent-card-final.neg-S { background: linear-gradient(135deg, #fef2f2, #f87171); border: 2px solid #b91c1c; }
.talent-card-final.neg-SS { background: linear-gradient(135deg, #450a0a, #7f1d1d); border: 2px solid #991b1b; color: #fca5a5; }
.talent-card-item .talent-rarity-tag { background: #f1f5f9; color: #64748b; }
.talent-card-item.revealed.common .talent-rarity-tag, .talent-card-item.revealed.D .talent-rarity-tag, .talent-card-item.revealed.C .talent-rarity-tag { background: linear-gradient(135deg, #94a3b8, #64748b); color: #fff; }
.talent-card-item.revealed.rare .talent-rarity-tag, .talent-card-item.revealed.B .talent-rarity-tag, .talent-card-item.revealed.A .talent-rarity-tag { background: linear-gradient(135deg, #f59e0b, #d97706); color: #fff; }
.talent-card-item.revealed.epic .talent-rarity-tag, .talent-card-item.revealed.S .talent-rarity-tag { background: linear-gradient(135deg, #ec4899, #a855f7); color: #fff; }
.talent-card-item.revealed.SS .talent-rarity-tag { background: linear-gradient(135deg, #f59e0b, #eab308, #f59e0b); color: #fff; text-shadow: 0 0 6px rgba(255,215,0,0.5); }
.talent-card-item.revealed.neg-common .talent-rarity-tag, .talent-card-item.revealed.neg-D .talent-rarity-tag, .talent-card-item.revealed.neg-C .talent-rarity-tag { background: linear-gradient(135deg, #ef4444, #dc2626); color: #fff; }
.talent-card-item.revealed.neg-rare .talent-rarity-tag, .talent-card-item.revealed.neg-B .talent-rarity-tag, .talent-card-item.revealed.neg-A .talent-rarity-tag { background: linear-gradient(135deg, #dc2626, #b91c1c); color: #fff; }
.talent-card-item.revealed.neg-epic .talent-rarity-tag, .talent-card-item.revealed.neg-S .talent-rarity-tag { background: linear-gradient(135deg, #7f1d1d, #450a0a); color: #fca5a5; }
.talent-card-item.revealed.neg-SS .talent-rarity-tag { background: linear-gradient(135deg, #7f1d1d, #450a0a); color: #fca5a5; text-shadow: 0 0 6px rgba(220,38,38,0.5); }
.talent-card-item.revealed { animation: card-reveal 0.4s ease; }
@keyframes card-reveal { from { transform: scale(0.95); opacity: 0.5; } to { transform: scale(1); opacity: 1; } }
.talent-bar { display: flex; align-items: center; gap: 12px; justify-content: center; margin-bottom: 28px; flex-wrap: wrap; }
.talent-bar-label { font-size: 18px; color: #64748b; }
.gender-row { display: flex; align-items: center; gap: 24px; justify-content: center; margin-bottom: 32px; }
.gender-label { font-size: 18px; color: #64748b; }
.bazi-section { max-width: 560px; margin: 0 auto 28px; }
.bazi-title { font-size: 20px; font-weight: 700; color: #6366f1; margin-bottom: 20px; }
.bazi-label { font-size: 16px; color: #64748b; text-align: right; padding-top: 12px; }
.points-info { font-size: 20px; color: #6366f1; margin-bottom: 28px; font-weight: 600; display: flex; align-items: center; justify-content: center; position: relative; }
.points-info .warn { color: #ef4444; }
.points-text { flex: 1; text-align: center; }
.btn-random { font-size: 14px; color: #6366f1; border-color: #6366f1; background: transparent; position: absolute; right: 0; }
.btn-random:hover { color: #fff; background: #6366f1; border-color: #6366f1; }
.attr-list { width: 100%; margin: 0 auto; display: flex; flex-direction: column; gap: 20px; }
.attr-row { display: flex; align-items: center; gap: 14px; }
.attr-emoji { font-size: 28px; width: 40px; text-align: center; }
.attr-label { font-size: 18px; color: #334155; width: 56px; text-align: right; font-weight: 500; }
.attr-slider-wrap { flex: 1; min-width: 0; }
.attr-value { font-size: 24px; font-weight: 800; color: #6366f1; width: 36px; text-align: center; }
.attr-btns { display: flex; gap: 8px; }
.step-playing { display: flex; flex-direction: column; }
.game-top-bar { padding-top: 12px; padding-bottom: 4px; background: linear-gradient(135deg, #f8fafc 0%, #eef2ff 50%, #e0e7ff 100%); position: sticky; top: 0; z-index: 100; }
.game-header { display: flex; justify-content: space-between; align-items: center; background: #fff; border-radius: 16px; padding: 12px 20px; margin-bottom: 8px; border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.04); }
.game-info { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.attr-bar-horizontal { background: #fff; border-radius: 16px; padding: 12px 20px; margin-bottom: 0; border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.04); }
.abh-attrs { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.abh-item { display: flex; align-items: center; gap: 4px; }
.abh-emoji { font-size: 16px; }
.abh-label { font-size: 12px; color: #64748b; }
.abh-value { font-size: 16px; font-weight: 700; color: #6366f1; min-width: 20px; text-align: center; }
.abh-item :deep(.el-progress) { flex: 1; }
.abh-item :deep(.el-progress__text) { font-size: 14px !important; color: #6366f1; }
.abh-item :deep(.el-progress-bar__outer) { background: #f1f5f9; }
.abh-talents { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-top: 10px; padding-top: 10px; border-top: 1px solid #f1f5f9; }
.abh-talents-label { font-size: 13px; color: #94a3b8; font-weight: 600; }
.abh-status { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-top: 8px; padding-top: 8px; border-top: 1px solid #f1f5f9; }
.abh-status-label { font-size: 13px; color: #94a3b8; font-weight: 600; }
.game-feed-area { flex: 1; }
.panel { background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 24px; box-shadow: 0 1px 3px rgba(0,0,0,0.04); }
.panel-title { font-size: 16px; font-weight: 600; color: #64748b; margin-bottom: 16px; text-transform: uppercase; letter-spacing: 1px; }
.intro-panel { text-align: left; cursor: pointer; transition: all 0.3s; margin-bottom: 0; }
.intro-panel:hover { background: #f8fafc; }
.intro-panel .background-text { font-size: 15px; color: #334155; line-height: 1.7; max-height: 80px; overflow-y: auto; }
.click-hint { margin-top: 32px; text-align: center; color: #94a3b8; font-size: 16px; animation: pulse-hint 2s ease-in-out infinite; }
@keyframes pulse-hint { 0%, 100% { opacity: 0.5; } 50% { opacity: 1; } }
.feed-panel { padding: 0; cursor: pointer; }
.feed-list { padding: 16px 12px; }
.feed-item { margin-bottom: 24px; animation: fadeInUp 0.5s ease; }
@keyframes fadeInUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
.feed-entry { padding: 12px 16px; background: #f8fafc; border-radius: 12px; width: 100%; box-sizing: border-box; }
.feed-age { font-size: 11px; color: #6366f1; font-weight: 700; margin-bottom: 4px; text-transform: uppercase; letter-spacing: 1px; }
.feed-text { font-size: 13px; color: #334155; line-height: 1.5; }
.feed-changes { margin-top: 12px; display: flex; gap: 10px; flex-wrap: wrap; }
.feed-event-block { padding: 14px 16px; background: linear-gradient(135deg, #f5f3ff, #eef2ff); border-radius: 12px; border: 1px solid #e0e7ff; width: 100%; box-sizing: border-box; }
.feed-continue { text-align: center; color: #94a3b8; font-size: 13px; padding: 12px; animation: pulse-hint 2s ease-in-out infinite; }
.feed-choice { display: flex; align-items: center; gap: 10px; justify-content: flex-end; animation: fadeInUp 0.4s ease; }
.choice-bubble { display: inline-block; background: linear-gradient(135deg, #6366f1, #4f46e5); color: #fff; padding: 6px 14px; border-radius: 14px 14px 4px 14px; font-size: 13px; font-weight: 600; max-width: 80%; word-break: break-all; box-shadow: 0 4px 12px rgba(99,102,241,0.3); }
.change-tag { font-size: 11px; padding: 3px 8px; border-radius: 6px; font-weight: 600; }
.change-tag.up { background: #f0fdf4; color: #16a34a; }
.change-tag.down { background: #fef2f2; color: #dc2626; }
.event-age { font-size: 11px; color: #6366f1; margin-bottom: 4px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; }
.event-title { font-size: 15px; font-weight: 700; color: #1e293b; margin-bottom: 8px; }
.event-desc { font-size: 13px; color: #475569; line-height: 1.5; margin-bottom: 14px; white-space: pre-wrap; }
.event-choices { display: flex; flex-direction: column; gap: 10px; }
.choice-btn { display: flex; align-items: center; gap: 12px; padding: 12px 16px; border: 1px solid #e2e8f0; border-radius: 12px; cursor: pointer; font-size: 13px; transition: all 0.3s; background: #fff; }
.choice-btn:hover { border-color: #6366f1; background: #f5f3ff; transform: translateX(6px); }
.choice-id { font-size: 11px; font-weight: 800; color: #6366f1; background: #eef2ff; padding: 3px 8px; border-radius: 6px; }
.choice-text { color: #334155; font-size: 13px; }
.loading-box { display: flex; align-items: center; gap: 12px; justify-content: center; padding: 28px; color: #64748b; font-size: 17px; }
.loading-icon { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.mid-draw-overlay { position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); z-index: 1000; display: flex; align-items: center; justify-content: center; }
.mid-draw-panel { background: #fff; border-radius: 16px; padding: 24px; max-width: 520px; width: 80%; text-align: center; }
.mid-draw-cards { flex-wrap: nowrap !important; min-height: auto !important; padding-top: 0 !important; }
.mid-draw-cards .talent-card-wrapper { flex: 1; }
.mid-draw-title { font-size: 20px; font-weight: 700; margin-bottom: 4px; }
.mid-draw-sub { font-size: 14px; color: #999; margin-bottom: 20px; }
.mid-draw-selected { display: flex; justify-content: center; padding: 32px 0; }
.talent-cards-selected { display: flex; justify-content: center; margin: 48px 0; }
.talent-selected-card { width: 200px; height: 280px; border-radius: 20px; transform: scale(1.2); display: flex; flex-direction: column; box-sizing: border-box; overflow: hidden; }
.stream-box { display: flex; align-items: flex-start; padding: 12px 16px; background: rgba(0,0,0,0.03); border-radius: 8px; min-height: 60px; }
.stream-loading-bar { flex-shrink: 0; border-top: 1px solid #e2e8f0; background: #fff; margin: 0; min-height: 56px; display: flex; align-items: center; justify-content: center; gap: 12px; padding: 14px 20px; font-size: 16px; color: #64748b; }
.stream-text { white-space: pre-wrap; word-break: break-all; line-height: 1.6; }
.stream-cursor { animation: blink 0.8s infinite; color: var(--el-color-primary); font-size: 14px; }
.typewriter-cursor { animation: blink 0.8s infinite; color: #6366f1; font-size: 14px; margin-left: 2px; }
@keyframes blink { 0%,50% { opacity: 1; } 51%,100% { opacity: 0; } }
.ending-card { max-width: 680px; margin: 0 auto; text-align: center; background: #fff; border-radius: 24px; padding: 56px 48px; border: 1px solid #e2e8f0; box-shadow: 0 4px 24px rgba(0,0,0,0.06); }
.ending-icon { font-size: 72px; margin-bottom: 24px; }
.ending-title { font-size: 38px; font-weight: 800; color: #1e293b; margin-bottom: 12px; }
.ending-name { font-size: 24px; color: #6366f1; margin-bottom: 24px; font-style: italic; }
.ending-score { margin-bottom: 36px; }
.score-num { font-size: 56px; font-weight: 900; color: #6366f1; }
.score-unit { font-size: 24px; color: #94a3b8; margin-left: 6px; }
.ending-section { text-align: left; margin-top: 28px; }
.ending-summary { font-size: 17px; color: #334155; line-height: 1.9; margin-bottom: 18px; }
.ending-personality { font-size: 16px; color: #64748b; line-height: 1.9; padding: 20px; background: #f8fafc; border-radius: 14px; border: 1px solid #e2e8f0; }
.final-attrs { display: flex; flex-wrap: wrap; gap: 14px; }
.fa-item { display: flex; align-items: center; gap: 10px; font-size: 17px; background: #f8fafc; padding: 12px 20px; border-radius: 12px; border: 1px solid #e2e8f0; }
.fa-emoji { font-size: 22px; }
.fa-label { color: #64748b; }
.fa-value { font-weight: 700; color: #6366f1; }
.timeline-list { max-height: 320px; overflow-y: auto; }
.timeline-list::-webkit-scrollbar { width: 4px; }
.timeline-list::-webkit-scrollbar-thumb { background: #e2e8f0; border-radius: 2px; }
.timeline-item { display: flex; gap: 12px; padding: 8px 0; border-bottom: 1px solid #f1f5f9; font-size: 15px; }
.tl-age { color: #6366f1; font-weight: 700; white-space: nowrap; min-width: 48px; font-size: 15px; }
.tl-event { color: #64748b; line-height: 1.6; font-size: 14px; }
:deep(.el-tag) { border: none; font-size: 14px; }
:deep(.el-radio-button__inner) { background: #fff; border-color: #e2e8f0 !important; color: #64748b; font-size: 16px; padding: 12px 24px; }
:deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) { background: linear-gradient(135deg, #6366f1, #4f46e5) !important; border-color: #6366f1 !important; color: #fff; }
:deep(.el-input__wrapper), :deep(.el-select__wrapper) { background: #fff !important; box-shadow: 0 0 0 1px #e2e8f0 !important; }
:deep(.el-input__inner) { color: #334155 !important; font-size: 16px; }
:deep(.el-slider__runway) { background: #e2e8f0 !important; }
:deep(.el-slider__bar) { background: linear-gradient(135deg, #6366f1, #4f46e5) !important; }
:deep(.el-slider__button) { border-color: #6366f1 !important; background: #fff !important; }
@media (max-width: 640px) {
  .life-container { padding: 12px 8px; }
  .step-section { width: 100%; min-height: auto; padding: 20px 16px; }
  .section-title { font-size: 24px; margin-bottom: 12px; }
  .section-desc { font-size: 14px; margin-bottom: 20px; }
  .world-cards { grid-template-columns: repeat(2, 1fr); gap: 12px; }
  .world-card { width: 100%; padding: 20px 12px; }
  .world-icon { font-size: 40px; }
  .world-name { font-size: 18px; }
  .step-actions { margin-top: auto; flex-direction: row; justify-content: center; padding-top: 20px; }
  .step-actions .btn-main { flex: 1; font-size: 15px; padding: 12px 16px; }
  .step-actions .btn-back { flex: 1; font-size: 15px; padding: 12px 16px; }
  .talent-card-item { height: 130px; padding: 14px 16px; }
  .talent-card-item .card-mystery { font-size: 24px; }
  .talent-card-item .card-mystery-text { font-size: 12px; }
  .talent-card-item .talent-name { font-size: 16px; }
  .talent-card-item .talent-desc { font-size: 13px; }
  .talent-card-item .talent-rarity-tag { font-size: 11px; }
  .talent-card-final { padding: 20px; }
  .talent-card-final .talent-name { font-size: 20px; }
  .talent-card-final .talent-desc { font-size: 14px; }
  .stream-loading-bar { font-size: 14px; padding: 12px 16px; }
  .mid-draw-panel { padding: 20px 16px; width: 95%; }
  .mid-draw-cards { gap: 8px; flex-wrap: wrap; justify-content: center; }
  .mid-draw-cards .talent-card-wrapper { flex: none; }
  .feed-text { font-size: 14px; }
  .feed-entry { padding: 14px 16px; }
  .feed-changes { gap: 6px; }
  .change-tag { font-size: 12px; padding: 4px 10px; }
  .points-info { font-size: 17px; }
  .talent-bar-label { font-size: 16px; }
  :deep(.el-radio-button__inner) { font-size: 14px; padding: 10px 16px; }
  :deep(.el-input__inner) { font-size: 14px; }
}
.mainline-cards { display: flex; gap: 20px; justify-content: center; margin: 32px 0; flex-wrap: wrap; }
.mainline-card { width: 180px; padding: 30px 20px; border-radius: 16px; background: #fff; border: 2px solid #e2e8f0; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 2px 8px rgba(0,0,0,0.04); }
.mainline-card:hover { border-color: #a5b4fc; transform: translateY(-4px); box-shadow: 0 12px 24px rgba(99,102,241,0.1); }
.mainline-card.selected { border-color: #6366f1; background: #f5f3ff; box-shadow: 0 12px 24px rgba(99,102,241,0.15); }
.mainline-icon { font-size: 48px; margin-bottom: 12px; }
.mainline-name { font-size: 18px; font-weight: 700; color: #1e293b; margin-bottom: 8px; }
.mainline-desc { font-size: 14px; color: #64748b; }
.btn-leaderboard { background: #fff !important; border: 2px solid #f59e0b !important; color: #f59e0b !important; font-weight: 700; min-width: 200px; font-size: 18px; padding: 14px 36px; box-sizing: border-box; }
.btn-leaderboard:hover { background: #fffbeb !important; }
.lb-badge { position: absolute; top: 16px; right: 16px; padding: 6px 14px; background: linear-gradient(135deg, #f59e0b, #d97706); border-radius: 20px; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; color: #fff; cursor: pointer; box-shadow: 0 2px 8px rgba(245,158,11,0.3); z-index: 10; transition: all 0.3s; letter-spacing: 0.5px; }
.lb-badge:hover { transform: scale(1.1); box-shadow: 0 6px 20px rgba(245,158,11,0.5); }
.lb-filters { display: flex; gap: 8px; justify-content: center; margin-bottom: 16px; flex-wrap: wrap; }
.lb-empty { text-align: center; color: #94a3b8; font-size: 16px; padding: 40px 0; }
.lb-list { display: flex; flex-direction: column; gap: 8px; margin-bottom: 20px; }
.lb-item { display: flex; align-items: center; gap: 12px; background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 12px 16px; transition: all 0.3s; }
.lb-item:hover { border-color: #a5b4fc; box-shadow: 0 4px 12px rgba(99,102,241,0.1); }
.lb-item:nth-child(1) { border-color: #fbbf24; background: linear-gradient(135deg, #fffbeb, #fef3c7); }
.lb-item:nth-child(2) { border-color: #9ca3af; background: linear-gradient(135deg, #f9fafb, #f3f4f6); }
.lb-item:nth-child(3) { border-color: #d97706; background: linear-gradient(135deg, #fff7ed, #fed7aa); }
.lb-rank { font-size: 20px; font-weight: 900; color: #6366f1; min-width: 36px; text-align: center; }
.lb-info { flex: 1; min-width: 0; }
.lb-header { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; flex-wrap: wrap; }
.lb-title { font-size: 15px; font-weight: 700; color: #1e293b; }
.lb-stats { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }
.lb-stat { font-size: 13px; color: #94a3b8; }
.lb-stat strong { color: #6366f1; font-weight: 700; margin-left: 4px; }
.lb-talents { display: flex; gap: 4px; }
.lb-score { text-align: center; min-width: 48px; }
.lb-score-num { font-size: 24px; font-weight: 900; color: #6366f1; }
.lb-score-label { font-size: 12px; color: #94a3b8; display: block; }
.feed-encounter { display: flex; gap: 12px; padding: 14px 18px; background: linear-gradient(135deg, #fef3c7, #fff7ed); border-radius: 14px; border: 1px solid #fbbf24; animation: fadeInUp 0.5s ease; width: 100%; box-sizing: border-box; }
.encounter-icon { font-size: 28px; flex-shrink: 0; }
.encounter-content { flex: 1; min-width: 0; }
.encounter-label { font-size: 11px; color: #d97706; font-weight: 700; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 6px; }
.encounter-header { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; flex-wrap: wrap; }
.encounter-name { font-size: 15px; font-weight: 700; color: #92400e; }
.encounter-talents { font-size: 12px; color: #b45309; }
.encounter-summary { font-size: 13px; color: #78350f; line-height: 1.5; }
.feed-death-hint { text-align: center; padding: 20px; animation: pulse-hint 2s ease-in-out infinite; }
.death-hint-text { font-size: 16px; color: #6366f1; font-weight: 600; }

@media (max-width: 375px) {
  .section-title { font-size: 20px; }
  .talent-card-flip { width: 85px; height: 119px; }
  .talent-selected-card { width: 100px; height: 140px; }
  .talent-name { font-size: 12px; }
  .talent-desc { font-size: 9px; }
  .event-title { font-size: 16px; }
  .event-desc { font-size: 13px; }
  .choice-btn { padding: 12px 16px; font-size: 13px; }
}
</style>
