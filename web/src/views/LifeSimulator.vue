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
        <div class="hero-card">
          <div class="hero-top">
            <div class="hero-kicker">LIFE RUN</div>
            <div class="lb-badge" @click="goToLeaderboard">排行榜</div>
          </div>
          <div class="section-title">AI 人生模拟器</div>
          <div class="section-desc">选择一个世界，开始你的人生旅程</div>
        </div>
        <div v-if="ipChecking" class="ongoing-check" style="text-align:center;padding:12px 0;color:#999">检测存档中...</div>
        <div v-else-if="ongoingGame" class="ongoing-panel">
          <div class="ongoing-title-row">
            <div>
              <div class="ongoing-eyebrow">继续上一世</div>
              <div class="ongoing-title">检测到未完成的人生</div>
            </div>
            <div class="ongoing-age">{{ ongoingGame.age }}岁</div>
          </div>
          <div class="ongoing-name">{{ ongoingGame.nickname || '匿名人生' }}</div>
          <div class="ongoing-info">
            <div class="ongoing-chip world">{{ WORLD_NAMES[ongoingGame.world] }}</div>
            <div class="ongoing-chip gender">{{ ongoingGame.gender }}</div>
            <div class="ongoing-chip ghost">当前进度已保留</div>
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
            <div class="abh-talents">
              <span class="abh-talents-label">天赋</span>
              <template v-if="gameData.talents && gameData.talents.length">
                <el-tag v-for="t in gameData.talents" :key="t.name" :type="talentTagType(t)" size="small">{{ t.name }}</el-tag>
              </template>
              <span v-else class="abh-empty">暂无</span>
            </div>
            <div class="abh-status">
              <span class="abh-status-label">状态</span>
              <template v-if="gameData.playerTags && gameData.playerTags.length">
                <el-tag v-for="tag in displayPlayerTags" :key="tag" :type="statusTagType(tag)" size="small">{{ statusTagLabel(tag) }}</el-tag>
              </template>
              <span v-else class="abh-empty">暂无</span>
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
            <el-button v-if="midDrawSelected" type="primary" size="large" round @click="closeMidDrawAndResume">继续人生</el-button>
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
          <div v-else-if="endingError" class="ending-loading">
            <div class="loading-box" style="flex-direction:column; padding:40px 0;">
              <span style="font-size:15px; color:#8b5d3b">{{ endingError }}</span>
              <el-button type="primary" size="large" round style="margin-top:18px" @click="retryFinishSummary">重新生成结局</el-button>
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
const endingError = ref('')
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
const deferredMidDrawEvent = ref(null)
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
const pendingStartPayload = ref(null)
const pendingEndingHint = ref(false)
const activeChoiceKey = ref('')
let startPrefetchPromise = null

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
    if (res.code !== 200) return showError(res.msg, '加载失败')
    const d = res.data
    if (typewriterTimer.value) {
      clearInterval(typewriterTimer.value)
      typewriterTimer.value = null
    }
    typewriterItem.value = null
    typewriterText.value = ''
    typewriterIndex.value = 0
    feedItems.value = []
  pendingItems.value = []
  pendingStartPayload.value = null
  pendingEndingHint.value = false
  activeChoiceKey.value = ''
  endingError.value = ''
  startPrefetchPromise = null
    gameFinishedButNotSummarized.value = false
    finishedGameData.value = null
    streamText.value = ''
    streamShowing.value = false
    choosing.value = false
    aiLoading.value = false
    midDrawVisible.value = false
    midDrawCards.value = []
    midDrawSelected.value = null
    midDrawSelectedIdx.value = -1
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
        if (entry.event && !isChoiceEchoLog(entry.event)) {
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
      prepareStartPayload(d.gameId)
    } else if (d.phase === 'birth') {
      const initData = await initBackgroundStory(d.gameId)
      if (initData) {
        background.value = initData.background
        gameData.value.timeline = [{ age: 0, event: `出生：${initData.background?.substring(0, 80)}...` }]
        currentEvent.value = null
        prepareStartPayload(d.gameId)
      } else {
        step.value = 'world'
        ongoingGame.value = g
        showError('出生背景生成失败，请重新继续游玩')
      }
    }
  } catch (e) {
    showError('加载游戏失败')
  }
}

async function doAbandonGame() {
  if (!ongoingGame.value) return
  restarting.value = true
  try {
    await lifeRestart({ gameId: ongoingGame.value.gameId })
    ongoingGame.value = null
  } catch (e) { showError('操作失败') }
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
    else showWarning(res.msg, '抽取失败')
  } catch (e) { showError('抽取失败') }
  drawing.value = false
}

// 刷新（换一张）指定位置的天赋卡，排除已有天赋名
async function refreshCard(idx) {
  refreshingIdx.value = idx
  try {
    const excludeNames = drawnTalents.value.map(t => t.name)
    const res = await lifeRefreshTalent({ world: form.world, rarity: drawRarity.value, excludeNames, isNegative: drawNegative.value })
    if (res.code === 200) drawnTalents.value[idx] = { ...res.data.card, rarity: res.data.card.grade || res.data.card.rarity, revealed: true, refreshed: true }
    else showWarning(res.msg, '刷新失败')
  } catch (e) { showError('刷新失败') }
  refreshingIdx.value = -1
}

// ===== 游戏创建与初始化 =====

// 流式获取AI生成的身世背景，返回 background 数据，失败返回 null
async function initBackgroundStory(gameId) {
  aiLoading.value = true; background.value = ''; streamText.value = ''; streamShowing.value = false
  try {
    const resp = await fetch('/api/life/init-story?stream=1', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ gameId }) })
    if (!resp.ok) { const err = await resp.json().catch(() => ({})); showError(err.msg, '初始化失败'); aiLoading.value = false; return null }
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
          else if (event === 'error' && dataStr) {
            try {
              const msg = JSON.parse(dataStr).msg
              if (!isNoiseErrorMessage(msg)) showError(msg, 'AI生成失败')
            } catch (e) {}
          }
        }
      }
    } else { const json = await resp.json(); initData = json.code === 200 ? json.data : null }
    streamShowing.value = false; aiLoading.value = false
    return initData
  } catch (e) { showError('初始化失败'); aiLoading.value = false; return null }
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
    if (res.code !== 200) { showError(res.msg, '创建失败'); creating.value = false; return }
    gameData.value = res.data; displayAttrs.value = { ...res.data.attrs }; gameStarted.value = false
    const initData = await initBackgroundStory(res.data.gameId)
    if (initData) {
      step.value = 'playing'
      background.value = initData.background
      gameData.value.timeline = [{ age: 0, event: `出生：${initData.background?.substring(0, 80)}...` }]
      currentEvent.value = null
      prepareStartPayload(res.data.gameId)
    } else {
      currentEvent.value = null
      background.value = ''
      step.value = 'attrs'
      showError('出生背景生成失败，请重试')
    }
  } catch (e) { showError('创建失败'); aiLoading.value = false }
  creating.value = false
}

// ===== 游戏进行与选择 =====

function prepareStartPayload(gameId) {
  if (!gameId || pendingStartPayload.value || startPrefetchPromise) return
  startPrefetchPromise = lifeChoose({ gameId, choiceId: 'start' })
    .then((res) => {
      if (res.code === 200) pendingStartPayload.value = res.data
    })
    .catch(() => {})
    .finally(() => { startPrefetchPromise = null })
}

function applyResponseState(resData) {
  lastResult.value = resData
  attrsBeforeResponse.value = { ...displayAttrs.value }
  gameData.value.attrs = resData.attrs
  gameData.value.age = resData.age
  gameData.value.timeline = resData.timeline || gameData.value.timeline
  currentEvent.value = resData.nextEvent || null
  if (resData.playerTags) gameData.value.playerTags = resData.playerTags
}

function isChoiceEchoLog(text) {
  return typeof text === 'string' && /^你选择了「[^」]+」$/.test(text.trim())
}

function safeMessage(value, fallback) {
  if (typeof value === 'string' && value.trim()) return value
  return fallback
}

function isNoiseErrorMessage(value) {
  return typeof value === 'string' && /^[0-9]+$/.test(value.trim())
}

function normalizeMessageInput(input, fallback) {
  if (typeof input === 'string') return safeMessage(input, fallback)
  if (input && typeof input === 'object') {
    return { ...input, message: safeMessage(input.message, fallback) }
  }
  return fallback
}

function showError(input, fallback = '操作失败') {
  return ElMessage.error(normalizeMessageInput(input, fallback))
}

function showWarning(input, fallback = '操作失败') {
  return ElMessage.warning(normalizeMessageInput(input, fallback))
}

function queueEndingHint() {
  pendingEndingHint.value = true
  maybeAppendEndingHint()
}

function maybeAppendEndingHint() {
  if (!pendingEndingHint.value || pendingItems.value.length > 0 || typewriterTimer.value) return
  pendingEndingHint.value = false
  const lastItem = feedItems.value[feedItems.value.length - 1]
  if (!lastItem || lastItem.type !== 'death_hint') {
    feedItems.value.push({ type: 'death_hint', text: '点击任意处查看人生总结...' })
    scrollFeed()
  }
}

// 开始游戏（点击背景故事后触发），发送 start 选择并处理结果
async function startGame() {
  choosing.value = true
  try {
    const prevLen = (gameData.value.timeline || []).length
    let startData = pendingStartPayload.value
    if (!startData && startPrefetchPromise) {
      await startPrefetchPromise
      startData = pendingStartPayload.value
    }
    if (!startData) {
      const res = await lifeChoose({ gameId: gameData.value.gameId, choiceId: 'start' })
      if (res.code !== 200) return showError(res.msg, '启动失败')
      startData = res.data
    }
    pendingStartPayload.value = null
    gameStarted.value = true
    if (background.value && !feedItems.value.some(item => item.type === 'log' && item.text === `出生：${background.value}`)) {
      feedItems.value.push({ type: 'log', age: 0, text: `出生：${background.value}`, attrChange: {} })
      scrollFeed()
    }
    applyResponseState(startData)
    buildPendingItems(startData, prevLen)
    if (startData.isFinished) {
      gameFinishedButNotSummarized.value = true
      finishedGameData.value = { finalAttrs: startData.attrs, timeline: startData.timeline || [] }
      revealAll()
      queueEndingHint()
    } else {
      revealNext()
    }
  } catch (e) { showError('启动失败：' + (e.message || '网络错误')) }
  finally { choosing.value = false }
}

// 做出人生选择：发送选择请求（支持流式响应），处理结果并更新动态
async function doChoose(choiceId) {
  const currentEventId = currentEvent.value?.eventId || currentEvent.value?.sourceEventId || currentEvent.value?.title || `${gameData.value.age}`
  const choiceKey = `${currentEventId}:${choiceId}`
  if (choosing.value || activeChoiceKey.value === choiceKey) return
  activeChoiceKey.value = choiceKey
  const lastEventItem = [...feedItems.value].reverse().find(i => i.type === 'event')
  const choiceText = lastEventItem?.event?.choices?.find(c => c.id === choiceId)?.text || choiceId
  const alreadyChosen = [...feedItems.value].reverse().find(i => i.type === 'choice' && i.age === (lastEventItem?.event?.age || gameData.value.age) && i.text === choiceText)
  if (!alreadyChosen) {
    feedItems.value.push({ type: 'choice', text: choiceText, age: lastEventItem?.event?.age || gameData.value.age }); scrollFeed()
  }
  choosing.value = true; streamText.value = ''; streamShowing.value = false
  try {
    const prevLen = gameData.value.timeline.length
    const resp = await fetch('/api/life/choose?stream=1', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ gameId: gameData.value.gameId, choiceId }) })
    if (!resp.ok) { const err = await resp.json().catch(() => ({})); showError(err.msg, '选择失败'); choosing.value = false; activeChoiceKey.value = ''; return }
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
          else if (event === 'error' && data) {
            try {
              const msg = JSON.parse(data).msg
              if (!isNoiseErrorMessage(msg)) showError(msg, 'AI生成失败')
            } catch (e) {}
          }
        }
      }
    } else { resData = await resp.json() }
    streamShowing.value = false; if (!resData) { choosing.value = false; activeChoiceKey.value = ''; return }
    applyResponseState(resData)
    if (resData.isFinished) {
      gameData.value.isFinished = true
      buildPendingItems(resData, prevLen)
      revealAll()
      displayAttrs.value = { ...resData.attrs }
      gameFinishedButNotSummarized.value = true
      finishedGameData.value = { finalAttrs: resData.attrs, timeline: gameData.value.timeline }
      queueEndingHint()
    } else if (resData.shouldDrawTalent) {
      deferredMidDrawEvent.value = resData.nextEvent || null
      buildPendingItems(resData, prevLen, { includeNextEvent: false })
      revealAll()
      choosing.value = false
      await triggerMidDraw(resData.shouldDrawTalent)
      return
    } else {
      buildPendingItems(resData, prevLen)
      revealNext()
    }
  } catch (e) { showError('请求失败') }
  activeChoiceKey.value = ''
  choosing.value = false
}

// ===== 游戏中途抽天赋 =====

// 触发中途天赋抽取，获取天赋卡牌并显示弹窗
async function triggerMidDraw(age) {
  feedItems.value.push({ type: 'log', age, text: `${age}岁时，命运之门再次开启，你获得了一次新的天赋机会。`, attrChange: {} })
  scrollFeed()
  await new Promise(r => setTimeout(r, 800))
  const res = await lifeMidGameDraw({ gameId: gameData.value.gameId, age })
  if (res && res.code === 200) { midDrawAge.value = age; midDrawRarity.value = res.data.rarity; midDrawNegative.value = !!res.data.negative; midDrawCards.value = res.data.cards.map(t => ({ ...t, rarity: t.grade || t.rarity, revealed: false, refreshed: false })); midDrawSelected.value = null; midDrawSelectedIdx.value = -1; midDrawVisible.value = true }
}

// 中途抽天赋时刷新（换一张）指定卡牌
async function doMidRefresh(idx) {
  midRefreshing.value = idx
  try { const excludeNames = midDrawCards.value.map(t => t.name); const res = await lifeRefreshTalent({ world: gameData.value.world, rarity: midDrawRarity.value, excludeNames, isNegative: midDrawNegative.value }); if (res.code === 200) midDrawCards.value[idx] = { ...res.data.card, rarity: res.data.card.grade || res.data.card.rarity, revealed: true, refreshed: true }; else showWarning(res.msg, '刷新失败') } catch (e) { showError('刷新失败') }
  midRefreshing.value = -1
}

// 中途抽天赋时确认选择，提交天赋并更新角色天赋列表
async function doMidSelect(idx) {
  const talent = midDrawCards.value[idx]
  try {
    const res = await lifeMidGameSelect({ gameId: gameData.value.gameId, age: midDrawAge.value, talent: { name: talent.name, grade: talent.grade || talent.rarity, rarity: talent.grade || talent.rarity, desc: talent.desc, effect: talent.effect || {}, negative: talent.negative } })
    if (res.code === 200) {
      midDrawSelected.value = talent
      gameData.value.talents = res.data.talents
      gameData.value.attrs = res.data.attrs
      displayAttrs.value = { ...res.data.attrs }
      feedItems.value.push({ type: 'log', age: midDrawAge.value, text: `你在${midDrawAge.value}岁获得了新天赋「${talent.name}」：${talent.desc}`, attrChange: {} })
      scrollFeed()
    } else showWarning(res.msg, '选择失败')
  } catch (e) { showError('选择失败') }
}

function closeMidDrawAndResume() {
  midDrawVisible.value = false
  if (deferredMidDrawEvent.value) {
    pendingItems.value.push({ type: 'event', event: deferredMidDrawEvent.value })
    deferredMidDrawEvent.value = null
    revealNext()
  }
}

// ===== 游戏重启与重置 =====

// 重新开始游戏（游戏进行中点击重新开始），调用后端重启接口
async function doRestart() {
  restarting.value = true
  try { const res = await lifeRestart({ gameId: gameData.value.gameId }); if (res.code === 200) { step.value = 'world'; resetForm(); ongoingGame.value = null } else showError(res.msg, '重启失败') } catch (e) { showError('重启失败') }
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
  if (typewriterTimer.value) clearInterval(typewriterTimer.value)
  typewriterTimer.value = null
  typewriterItem.value = null
  typewriterText.value = ''
  typewriterIndex.value = 0
  choosing.value = false
  streamText.value = ''
  streamShowing.value = false
  aiLoading.value = false
  midDrawVisible.value = false
  midDrawCards.value = []
  midDrawSelected.value = null
  midDrawSelectedIdx.value = -1
  deferredMidDrawEvent.value = null
  endingError.value = ''
  drawnTalents.value = []; selectedTalent.value = null; selectedIdx.value = -1; drawRarity.value = ''; gameData.value = { attrs: {}, talents: [], timeline: [], world: '', playerTags: [] }; displayAttrs.value = {}; attrsBeforeResponse.value = {}; background.value = ''; currentEvent.value = null; lastResult.value = null; ending.value = { ending: {}, finalAttrs: {}, timeline: [] }; gameStarted.value = false; feedItems.value = []; pendingItems.value = []; gameFinishedButNotSummarized.value = false; finishedGameData.value = null; ongoingGame.value = null; pendingStartPayload.value = null; pendingEndingHint.value = false; activeChoiceKey.value = ''; startPrefetchPromise = null
}

// ===== 动态消息与打字机效果 =====

// 根据后端响应构建待显示的消息队列（时间线条目 + 偶遇 + 事件）
function buildPendingItems(data, prevLen, options = {}) {
  const { includeNextEvent = true } = options
  const items = []; const newEntries = (data.timeline || []).slice(prevLen)
  const plainPhrases = ['平淡的一年', '生活费', '时光飞逝', '悄然流逝']
  for (const entry of newEntries) {
    const text = entry.event || ''
    if (!text) continue
    if (isChoiceEchoLog(text)) continue
    if (data.isFinished || data.nextEvent === null) {
      if (plainPhrases.some(p => text.includes(p))) continue
    }
    items.push({ type: 'log', age: entry.age, text, attrChange: entry.attrChange || {} })
  }
  if (includeNextEvent && data.nextEvent) items.push({ type: 'event', event: data.nextEvent })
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
  maybeAppendEndingHint()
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
    if (pendingItems.value.length === 0) maybeAppendEndingHint()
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
      if (pendingItems.value.length === 0) maybeAppendEndingHint()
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
    retryFinishSummary()
    return
  }
  if (pendingItems.value.length > 0 && !choosing.value) revealNext() 
}

function retryFinishSummary() {
  endingError.value = ''
  endingLoading.value = true
  lifeFinish({ gameId: gameData.value.gameId }).then(finRes => {
    if (finRes.code === 200 && finRes.data?.ending?.title_name && finRes.data?.ending?.score > 0 && finRes.data?.ending?.summary) {
      ending.value = finRes.data
      return
    }
    endingError.value = finRes.msg || 'AI结局生成不完整，请重试'
  }).catch(() => {
    endingError.value = 'AI结局生成失败，请重试'
  }).finally(() => { endingLoading.value = false })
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
  } catch (e) { showError('获取排行榜失败') }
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
.life-page {
  min-height: 100vh;
  width: 100%;
  position: relative;
  background:
    radial-gradient(circle at top left, rgba(255, 184, 108, 0.28), transparent 22%),
    radial-gradient(circle at 100% 12%, rgba(109, 170, 255, 0.20), transparent 24%),
    linear-gradient(180deg, #fffdf7 0%, #fff8ef 44%, #fff3e6 100%);
  font-family: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
}

.life-page::before {
  content: "";
  position: absolute;
  inset: 0;
  background:
    linear-gradient(rgba(255, 255, 255, 0.42), rgba(255, 255, 255, 0.42)),
    url("data:image/svg+xml,%3Csvg width='96' height='96' viewBox='0 0 96 96' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23f59e0b' fill-opacity='0.05'%3E%3Ccircle cx='12' cy='12' r='2'/%3E%3Ccircle cx='48' cy='48' r='2'/%3E%3Ccircle cx='84' cy='24' r='2'/%3E%3Ccircle cx='72' cy='84' r='2'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E");
  pointer-events: none;
}

.life-container {
  width: 490px;
  max-width: 100%;
  margin: 0 auto;
  padding: 22px 0 36px;
  position: relative;
  z-index: 1;
}

.step-section {
  width: 100%;
  min-height: 860px;
  box-sizing: border-box;
  padding: 28px 22px 24px;
  border-radius: 30px;
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid rgba(243, 224, 203, 0.95);
  box-shadow:
    0 24px 60px rgba(189, 129, 70, 0.10),
    inset 0 1px 0 rgba(255, 255, 255, 0.9);
  display: flex;
  flex-direction: column;
  text-align: center;
  position: relative;
  overflow: hidden;
}

.step-section::before {
  content: "";
  position: absolute;
  inset: 0;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.68), transparent 18%),
    radial-gradient(circle at top, rgba(255, 186, 96, 0.13), transparent 30%);
  pointer-events: none;
}

.step-section > * {
  position: relative;
  z-index: 1;
}

.step-section .step-actions {
  margin-top: auto;
}

.hero-card {
  position: relative;
  margin-bottom: 22px;
  padding: 22px 20px 24px;
  border-radius: 28px;
  background:
    radial-gradient(circle at top right, rgba(110, 174, 255, 0.28), transparent 26%),
    radial-gradient(circle at bottom left, rgba(255, 183, 109, 0.18), transparent 30%),
    linear-gradient(180deg, #fffaf3, #fffdf9);
  border: 1px solid #f1e3d2;
  box-shadow: 0 16px 40px rgba(201, 164, 116, 0.1);
}

.hero-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.hero-kicker {
  display: inline-flex;
  align-items: center;
  padding: 7px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.82);
  border: 1px solid #f1e3d2;
  color: #c57b35;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.18em;
}

.section-title {
  margin: 16px 0 14px;
  font-size: 31px;
  font-weight: 800;
  color: #2a2118;
  letter-spacing: 0.02em;
}

.section-desc {
  margin: 0 auto 28px;
  max-width: 360px;
  color: #8f7e70;
  font-size: 14px;
  line-height: 1.75;
}

.ongoing-panel,
.world-card,
.talent-card-item,
.points-info,
.attr-row,
.panel,
.feed-entry,
.feed-event-block,
.feed-encounter,
.lb-item,
.ending-card,
.mid-draw-panel,
.choice-btn,
.fa-item,
.ending-personality {
  background: #fffdf9;
  border: 1px solid #f1e5d7;
  box-shadow: 0 10px 24px rgba(201, 164, 116, 0.08);
}

.ongoing-panel {
  padding: 20px 18px 18px;
  margin-bottom: 22px;
  border-radius: 26px;
  background:
    radial-gradient(circle at top left, rgba(255, 185, 110, 0.18), transparent 36%),
    linear-gradient(180deg, #fff9f3, #fffdf9);
}

.ongoing-title-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
  text-align: left;
}

.ongoing-eyebrow {
  margin-bottom: 6px;
  color: #d08a44;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.08em;
}

.ongoing-title {
  font-size: 20px;
  font-weight: 800;
  color: #523627;
  line-height: 1.25;
}

.ongoing-age {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 54px;
  padding: 8px 12px;
  border-radius: 999px;
  background: #fff1df;
  color: #d47b2f;
  font-size: 14px;
  font-weight: 800;
}

.ongoing-name {
  margin-bottom: 14px;
  text-align: left;
  color: #2f241c;
  font-size: 28px;
  font-weight: 800;
  line-height: 1.15;
}

.ongoing-info,
.ongoing-actions,
.game-info,
.lb-header,
.lb-stats,
.abh-talents,
.abh-status {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  flex-wrap: wrap;
}

.ongoing-info {
  justify-content: flex-start;
  margin-bottom: 16px;
}

.ongoing-chip {
  display: inline-flex;
  align-items: center;
  min-height: 32px;
  padding: 0 12px;
  border-radius: 999px;
  background: #fffdf9;
  border: 1px solid #f0dfcb;
  color: #7a6756;
  font-size: 13px;
  font-weight: 700;
}

.ongoing-chip.world {
  color: #4c84d9;
  background: #f2f7ff;
}

.ongoing-chip.gender {
  color: #5d78cc;
  background: #f4f7ff;
}

.ongoing-chip.ghost {
  color: #b08155;
  background: #fff7ef;
}

.ongoing-actions {
  justify-content: stretch;
  gap: 12px;
}

.ongoing-actions .el-button {
  flex: 1;
  min-width: 0;
  height: 48px;
  font-size: 17px;
  font-weight: 800;
}

.world-cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 28px;
}

.world-card {
  min-height: 156px;
  padding: 22px 14px;
  border-radius: 22px;
  cursor: pointer;
  transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
}

.world-card:hover {
  transform: translateY(-4px);
  border-color: #f5c38f;
  box-shadow: 0 20px 34px rgba(219, 154, 87, 0.14);
}

.world-card.selected {
  background: linear-gradient(180deg, #fff0dc 0%, #fff9f1 100%);
  border-color: #f0b56d;
  box-shadow: 0 18px 34px rgba(232, 157, 77, 0.18);
}

.world-icon {
  font-size: 34px;
  margin-bottom: 10px;
}

.world-name {
  font-size: 17px;
  font-weight: 700;
  color: #30251b;
  margin-bottom: 5px;
}

.world-desc {
  font-size: 12px;
  line-height: 1.6;
  color: #8e7e71;
}

.step-actions {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin-top: 28px;
}

.btn-main,
.btn-back,
.btn-leaderboard {
  min-width: 156px;
  height: 46px;
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 0.02em;
  border-radius: 999px !important;
}

.btn-main {
  background: linear-gradient(135deg, #ffb86c, #f08a4b) !important;
  border: none !important;
  color: #fff !important;
  box-shadow: 0 14px 28px rgba(240, 138, 75, 0.28);
}

.btn-main:hover {
  transform: translateY(-2px);
  box-shadow: 0 18px 32px rgba(240, 138, 75, 0.34);
}

.btn-main:disabled,
.btn-main.is-disabled {
  opacity: 0.45;
  box-shadow: none;
}

.btn-back,
.btn-leaderboard {
  background: #fff !important;
  border: 1px solid #e8d7c5 !important;
  color: #7d6857 !important;
}

.btn-back:hover,
.btn-leaderboard:hover {
  border-color: #f0b56d !important;
  color: #c96f2d !important;
}

.nickname-row,
.gender-row,
.talent-bar,
.points-info {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  flex-wrap: wrap;
}

.nickname-row {
  margin-bottom: 22px;
}

.gender-row {
  margin-bottom: 26px;
}

.talent-bar {
  margin-bottom: 18px;
}

.talent-bar-label,
.gender-label,
.bazi-title {
  color: #7c6757;
  font-size: 15px;
  font-weight: 700;
}

.talent-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin: 18px 0;
  flex: 1;
}

.talent-card-item {
  min-height: 136px;
  padding: 18px 20px;
  border-radius: 24px;
  position: relative;
  overflow: hidden;
  cursor: pointer;
  transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.talent-card-item.selected {
  transform: translateY(-2px);
  border-color: #f0b56d;
}

.talent-card-item:not(.revealed) {
  background: linear-gradient(135deg, #fff5e8, #fff0df);
  border-color: #f5d2a6;
}

.talent-card-item:not(.revealed)::before {
  content: "";
  position: absolute;
  inset: -30%;
  background: radial-gradient(circle, rgba(255, 185, 108, 0.18), transparent 58%);
  animation: cardGlow 4s ease-in-out infinite;
}

.talent-card-item.revealed.common,
.talent-card-final.common,
.talent-card-item.revealed.D,
.talent-card-item.revealed.C {
  background: linear-gradient(135deg, #fffdf8, #f7f1e8);
}

.talent-card-item.revealed.rare,
.talent-card-final.rare,
.talent-card-item.revealed.A,
.talent-card-item.revealed.B {
  background: linear-gradient(135deg, #fff4df, #ffedd4);
  border-color: #f3be73;
}

.talent-card-item.revealed.epic,
.talent-card-final.epic,
.talent-card-item.revealed.S,
.talent-card-item.revealed.SS {
  background: linear-gradient(135deg, #ecf5ff, #fff1df);
  border-color: #89bfff;
}

.card-mystery {
  font-size: 28px;
  color: #de7b36;
  margin-bottom: 8px;
}

.card-mystery-text {
  color: #a27a5e;
  font-size: 13px;
  letter-spacing: 0.1em;
}

.talent-rarity-tag {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(237, 128, 65, 0.10);
  color: #c96f2d;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.12em;
}

.talent-name {
  margin-top: 10px;
  font-size: 18px;
  font-weight: 800;
  color: #2e241a;
}

.talent-desc {
  margin-top: 8px;
  color: #7d6b5e;
  font-size: 13px;
  line-height: 1.65;
}

.card-refresh-btn {
  margin-top: 10px;
}

.talent-result {
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1;
  margin: 20px 0;
}

.talent-card-final {
  width: 100%;
  padding: 26px 24px;
  border-radius: 24px;
  text-align: center;
}

.talent-card-final .talent-name {
  font-size: 24px;
}

.talent-card-final .talent-desc {
  font-size: 14px;
}

.draw-hint {
  flex: 1;
  display: grid;
  place-items: center;
  gap: 10px;
  color: #9a887c;
}

.draw-hint-icon {
  font-size: 46px;
}

.points-info {
  position: relative;
  padding: 14px 16px;
  border-radius: 18px;
  margin-bottom: 18px;
}

.points-text {
  font-size: 16px;
  font-weight: 700;
  color: #7d6857;
}

.points-text span {
  margin-left: 6px;
  color: #de7b36;
  font-size: 24px;
  font-weight: 900;
}

.points-text .warn {
  color: #d94b4b;
}

.btn-random {
  background: #fff6ed !important;
  border: 1px solid #f0c79d !important;
  color: #c96f2d !important;
}

.attr-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.attr-row {
  display: grid;
  grid-template-columns: 34px 52px minmax(0, 1fr) 30px;
  align-items: center;
  gap: 10px;
  padding: 14px 16px;
  border-radius: 18px;
}

.attr-emoji {
  font-size: 20px;
}

.attr-label {
  text-align: left;
  color: #51453b;
  font-size: 14px;
  font-weight: 700;
}

.attr-slider-wrap {
  min-width: 0;
}

.attr-value {
  color: #de7b36;
  font-size: 20px;
  font-weight: 900;
}

.bazi-section {
  margin-bottom: 22px;
}

.bazi-title {
  margin-bottom: 14px;
}

.bazi-label {
  padding-top: 10px;
  color: #7d6857;
  font-size: 14px;
  text-align: right;
}

.step-playing {
  min-height: 860px;
}

.game-top-bar {
  position: sticky;
  top: 0;
  z-index: 20;
  padding-bottom: 10px;
  background: linear-gradient(180deg, rgba(255, 248, 239, 0.96), rgba(255, 248, 239, 0.72), transparent);
}

.game-header,
.attr-bar-horizontal {
  border-radius: 20px;
  padding: 14px 16px;
}

.game-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}

.attr-bar-horizontal {
  text-align: left;
  min-height: 190px;
  box-sizing: border-box;
}

.abh-attrs {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(96px, 1fr));
  gap: 8px;
}

.abh-item {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 8px 10px;
  border-radius: 14px;
  background: #fff7ef;
}

.abh-label,
.abh-talents-label,
.abh-status-label {
  font-size: 12px;
  color: #8d7b6e;
  white-space: nowrap;
}

.abh-value {
  font-size: 14px;
  font-weight: 800;
  color: #de7b36;
  white-space: nowrap;
  flex-shrink: 0;
}

.abh-talents,
.abh-status {
  justify-content: flex-start;
  align-items: flex-start;
  padding-top: 10px;
  margin-top: 10px;
  border-top: 1px solid #f4e7d6;
  min-height: 34px;
  box-sizing: border-box;
}

.abh-empty {
  color: #b6a18f;
  font-size: 12px;
  line-height: 22px;
}

.panel {
  border-radius: 22px;
  padding: 20px;
}

.intro-panel {
  text-align: left;
  cursor: pointer;
}

.background-text,
.feed-text,
.event-desc,
.encounter-summary,
.ending-summary,
.ending-personality,
.tl-event {
  color: #56493f;
  line-height: 1.8;
}

.click-hint,
.feed-continue {
  margin-top: 16px;
  color: #de7b36;
  font-size: 13px;
  font-weight: 700;
}

.feed-panel {
  padding: 0;
}

.feed-list {
  padding: 14px 12px;
}

.feed-item {
  margin-bottom: 18px;
  animation: fadeInUp 0.35s ease;
}

.feed-entry,
.feed-event-block,
.feed-choice,
.feed-encounter {
  width: 100%;
  box-sizing: border-box;
  border-radius: 18px;
  padding: 14px 16px;
}

.feed-age,
.event-age {
  display: inline-flex;
  padding: 4px 10px;
  border-radius: 999px;
  background: #fff2e2;
  color: #c96f2d;
  font-size: 11px;
  font-weight: 800;
  margin-bottom: 8px;
}

.feed-changes {
  margin-top: 12px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.change-tag {
  padding: 4px 9px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
}

.change-tag.up {
  background: #eefbf1;
  color: #1b8f4b;
}

.change-tag.down {
  background: #fff0ef;
  color: #d94b4b;
}

.feed-event-block {
  background: linear-gradient(135deg, #fff7eb, #fffdf8);
}

.event-title {
  margin-bottom: 8px;
  font-size: 16px;
  font-weight: 800;
  color: #30251b;
}

.event-choices {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 14px;
}

.choice-btn {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  border-radius: 16px;
  cursor: pointer;
  transition: transform 0.22s ease, border-color 0.22s ease, background 0.22s ease;
}

.choice-btn:hover {
  transform: translateX(4px);
  border-color: #f0b56d;
  background: #fff7ef;
}

.choice-id {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  padding: 3px 7px;
  border-radius: 999px;
  background: #edf5ff;
  color: #4e7fcb;
  font-size: 11px;
  font-weight: 800;
}

.choice-text {
  color: #4f433a;
  font-size: 13px;
}

.feed-choice {
  display: flex;
  align-items: center;
  gap: 10px;
  justify-content: flex-end;
  background: transparent;
  border: none;
  box-shadow: none;
  padding: 0;
}

.choice-bubble {
  max-width: 82%;
  padding: 9px 14px;
  border-radius: 18px 18px 6px 18px;
  background: linear-gradient(135deg, #ffb86c, #f08a4b);
  color: #fff;
  font-size: 13px;
  font-weight: 700;
  box-shadow: 0 8px 18px rgba(240, 138, 75, 0.24);
}

.feed-encounter {
  display: flex;
  gap: 12px;
  background: linear-gradient(135deg, #fff6e8, #fff2df);
}

.encounter-icon {
  font-size: 26px;
  flex-shrink: 0;
}

.encounter-content {
  flex: 1;
  min-width: 0;
}

.encounter-label {
  margin-bottom: 6px;
  color: #c96f2d;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.encounter-header {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 6px;
}

.encounter-name {
  color: #65452d;
  font-size: 15px;
  font-weight: 800;
}

.encounter-talents {
  color: #8b6746;
  font-size: 12px;
}

.loading-box,
.stream-loading-bar,
.stream-box {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
}

.loading-box {
  padding: 24px;
  color: #887467;
}

.loading-icon {
  display: inline-flex;
  animation: spin 0.9s linear infinite;
  transform-origin: center;
}

.stream-loading-bar,
.stream-box {
  min-height: 58px;
  border-radius: 16px;
  padding: 14px 16px;
  background: #fff9f3;
  border: 1px solid #f1e5d7;
}

.stream-box {
  justify-content: flex-start;
}

.stream-cursor,
.typewriter-cursor {
  animation: blink 0.9s step-end infinite;
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.mid-draw-overlay {
  position: fixed;
  inset: 0;
  background: rgba(118, 89, 63, 0.24);
  backdrop-filter: blur(6px);
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
}

.mid-draw-panel {
  width: min(92vw, 490px);
  border-radius: 24px;
  padding: 22px 18px;
}

.mid-draw-title {
  font-size: 20px;
  font-weight: 800;
  color: #30251b;
}

.mid-draw-sub {
  margin-top: 4px;
  margin-bottom: 16px;
  color: #8e7e71;
  font-size: 13px;
}

.lb-badge {
  position: absolute;
  top: 18px;
  right: 18px;
  z-index: 4;
  padding: 7px 14px;
  border-radius: 999px;
  background: linear-gradient(135deg, #79b7ff, #5a93f0);
  color: #fff;
  font-size: 12px;
  font-weight: 800;
  cursor: pointer;
  box-shadow: 0 10px 18px rgba(90, 147, 240, 0.22);
}

.lb-filters {
  display: flex;
  gap: 8px;
  justify-content: center;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.lb-empty {
  color: #9a887c;
  font-size: 15px;
  padding: 34px 0;
}

.lb-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 18px;
}

.lb-item {
  display: grid;
  grid-template-columns: 34px minmax(0, 1fr) auto;
  gap: 12px;
  align-items: center;
  padding: 14px 15px;
  border-radius: 18px;
  text-align: left;
}

.lb-rank {
  font-size: 19px;
  font-weight: 900;
  color: #de7b36;
  text-align: center;
}

.lb-title {
  color: #32271d;
  font-size: 14px;
  font-weight: 800;
}

.lb-stat {
  font-size: 12px;
  color: #8e7e71;
}

.lb-stat strong {
  margin-left: 4px;
  color: #de7b36;
}

.lb-score {
  text-align: right;
}

.lb-score-num {
  display: block;
  font-size: 26px;
  font-weight: 900;
  color: #4e7fcb;
}

.lb-score-label {
  font-size: 11px;
  color: #9a887c;
}

.ending-card {
  padding: 30px 22px;
  border-radius: 26px;
  text-align: center;
}

.ending-icon {
  font-size: 54px;
  margin-bottom: 16px;
}

.ending-title {
  font-size: 28px;
  font-weight: 800;
  color: #2f241a;
  margin-bottom: 10px;
}

.ending-name {
  font-size: 18px;
  color: #c96f2d;
  margin-bottom: 18px;
}

.score-num {
  font-size: 52px;
  font-weight: 900;
  color: #de7b36;
}

.score-unit {
  margin-left: 4px;
  color: #9a887c;
  font-size: 20px;
}

.ending-section {
  margin-top: 22px;
  text-align: left;
}

.panel-title {
  margin-bottom: 12px;
  color: #8d7b6e;
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.final-attrs {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.fa-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border-radius: 14px;
}

.fa-label {
  color: #7e6b5d;
}

.fa-value {
  color: #de7b36;
  font-weight: 800;
}

.timeline-list {
  max-height: 300px;
  overflow-y: auto;
}

.timeline-item {
  display: flex;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid #f3e7d9;
}

.tl-age {
  min-width: 46px;
  color: #4e7fcb;
  font-weight: 800;
}

.feed-death-hint {
  text-align: center;
  padding: 16px;
}

.death-hint-text {
  color: #de7b36;
  font-weight: 700;
}

.mainline-cards {
  display: flex;
  gap: 12px;
  justify-content: center;
  margin: 24px 0;
  flex-wrap: wrap;
}

.mainline-card {
  width: 180px;
  padding: 22px 16px;
  border-radius: 18px;
  background: #fffdf9;
  border: 1px solid #f1e5d7;
}

.mainline-icon {
  font-size: 42px;
  margin-bottom: 10px;
}

.mainline-name {
  font-size: 16px;
  font-weight: 800;
  color: #32271d;
  margin-bottom: 6px;
}

.mainline-desc {
  font-size: 13px;
  color: #8d7b6e;
}

:deep(.el-tag) {
  border: none;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  padding: 3px 10px;
  height: auto;
}

:deep(.el-input__wrapper),
:deep(.el-select__wrapper) {
  background: #fffdf9 !important;
  border-radius: 16px !important;
  box-shadow: 0 0 0 1px #eadfce !important;
}

:deep(.el-input__inner) {
  color: #4f433a !important;
  font-size: 15px;
}

:deep(.el-radio-button__inner) {
  background: #fffdf9;
  border-color: #eadfce !important;
  color: #7d6959;
  padding: 11px 18px;
}

:deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) {
  background: linear-gradient(135deg, #ffb86c, #f08a4b) !important;
  border-color: #f08a4b !important;
  color: #fff !important;
}

:deep(.el-slider__runway) {
  background: #f2e7da !important;
}

:deep(.el-slider__bar) {
  background: linear-gradient(90deg, #ffb86c, #f08a4b) !important;
}

:deep(.el-slider__button) {
  border-color: #f08a4b !important;
  background: #fff !important;
}

@keyframes cardGlow {
  0%,
  100% {
    transform: translate(0, 0);
  }
  50% {
    transform: translate(8%, 8%);
  }
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(12px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes blink {
  50% {
    opacity: 0;
  }
}

@media (max-width: 640px) {
  .life-container {
    width: 100%;
    padding: 12px 8px 22px;
  }

  .step-section {
    min-height: auto;
    padding: 24px 16px 18px;
    border-radius: 24px;
  }

  .section-title {
    font-size: 25px;
  }

  .world-cards {
    gap: 10px;
  }

  .world-card {
    min-height: 144px;
    padding: 18px 10px;
  }

  .step-actions {
    flex-direction: column;
  }

  .btn-main,
  .btn-back,
  .btn-leaderboard {
    width: 100%;
  }

  .attr-row {
    grid-template-columns: 28px 48px minmax(0, 1fr) 28px;
    gap: 8px;
  }
}
</style>
