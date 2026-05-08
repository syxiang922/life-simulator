<template>
  <div class="life-page">
    <div class="life-container">
      <div v-if="step === 'world'" class="step-section">
        <div class="section-icon">🌍</div>
        <div class="section-title">AI 人生模拟器</div>
        <div class="section-desc">选择一个世界，开始你的人生旅程</div>
        <div class="nickname-row">
          <el-input v-model="form.nickname" placeholder="输入你的昵称" size="large" maxlength="12" clearable style="max-width:280px">
            <template #prefix><span style="font-size:18px">👤</span></template>
          </el-input>
        </div>
        <div class="world-cards">
          <div v-for="w in worlds" :key="w.key" :class="['world-card', { selected: form.world === w.key }]" @click="form.world = w.key">
            <div class="world-icon">{{ w.icon }}</div>
            <div class="world-name">{{ w.name }}</div>
            <div class="world-desc">{{ w.desc }}</div>
          </div>
        </div>
        <div class="step-actions">
          <el-button type="primary" size="large" round @click="goToTalents" :disabled="!form.world" class="btn-main">开始这一世</el-button>
          <el-button size="large" round @click="goToLeaderboard" class="btn-leaderboard">🏆 排行榜</el-button>
        </div>
      </div>

      <div v-if="step === 'talents'" class="step-section">
        <div class="section-title">{{ selectedTalent ? '你选择了' : '请选择你的天赋' }}</div>
        <div v-if="selectedTalent" class="talent-cards-selected">
          <div :class="['tc-back', 'talent-selected-card', selectedTalent.negative ? 'neg-' + selectedTalent.rarity : selectedTalent.rarity]">
            <div class="card-top"><div class="talent-rarity-tag">{{ rarityNames[selectedTalent.rarity] }}</div></div>
            <div class="card-middle"><div class="talent-name">{{ selectedTalent.name }}</div></div>
            <div class="card-bottom"><div class="talent-desc">{{ selectedTalent.desc }}</div></div>
          </div>
        </div>
        <div v-else class="talent-cards">
          <div v-for="(t, idx) in drawnTalents" :key="idx" :class="['talent-card-wrapper', { selected: selectedIdx === idx }]">
            <div :class="['talent-card-flip', { flipped: t.revealed }]" @click="handleCardClick(idx)">
              <div class="tc-front">
                <div class="card-icon-wrapper"><div class="card-icon-main">✦</div><div class="card-icon-ring"></div><div class="card-icon-ring ring-2"></div></div>
                <div class="talent-back-text">点击翻牌</div>
              </div>
              <div :class="['tc-back', t.negative ? 'neg-' + t.rarity : t.rarity]">
                <div class="card-top"><div class="talent-rarity-tag">{{ talentRarityText(t) }}</div></div>
                <div class="card-middle"><div class="talent-name">{{ t.name }}</div></div>
                <div class="card-bottom"><div class="talent-desc">{{ t.desc }}</div></div>
              </div>
            </div>
            <div v-if="t.revealed && !t.refreshed" class="card-refresh-btn">
              <el-button size="small" round @click.stop="refreshCard(idx)" :loading="refreshingIdx === idx"><el-icon><Refresh /></el-icon> 换一张</el-button>
            </div>
          </div>
          <div v-if="drawnTalents.length === 0" class="draw-hint"><p>命运之手已准备好</p></div>
        </div>
        <div class="step-actions">
          <el-button size="large" round @click="step = 'world'">返回</el-button>
          <template v-if="drawnTalents.length === 0">
            <el-button type="primary" size="large" round @click="doDrawTalents" :loading="drawing" :disabled="!form.world" class="btn-main">揭示命运</el-button>
          </template>
          <template v-else-if="!selectedTalent">
            <el-button type="primary" size="large" round @click="handleRevealFate" :disabled="selectedIdx === -1" class="btn-main">揭示命运</el-button>
          </template>
          <template v-else>
            <el-button type="primary" size="large" round @click="goToAttrs" class="btn-main">开始分配属性</el-button>
          </template>
        </div>
      </div>

      <div v-if="step === 'attrs'" class="step-section">
        <div class="section-icon">{{ worldIcons[form.world] || '🎲' }}</div>
        <div class="section-title">{{ currentWorldName }} · 属性分配</div>
        <div class="talent-bar">
          <span class="talent-bar-label">天赋：</span>
          <el-tag v-if="selectedTalent" :type="selectedTalent.rarity === 'epic' ? 'danger' : selectedTalent.rarity === 'rare' ? 'warning' : 'info'" size="small">{{ selectedTalent.name }}</el-tag>
        </div>
        <div class="gender-row">
          <span class="gender-label">性别</span>
          <el-radio-group v-model="form.gender" size="large">
            <el-radio-button value="男">👦 男</el-radio-button>
            <el-radio-button value="女">👧 女</el-radio-button>
          </el-radio-group>
        </div>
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
          <div class="points-info">剩余点数：<span :class="{ warn: remainingPoints < 0 }">{{ remainingPoints }}</span></div>
          <div class="attr-list">
            <div class="attr-row" v-for="(item, key) in attrConfig" :key="key">
              <div class="attr-emoji">{{ item.emoji }}</div>
              <div class="attr-label">{{ item.label }}</div>
              <div class="attr-slider-wrap"><el-slider v-model="form.attrs[key]" :min="0" :max="10" :step="1" :show-tooltip="false" @input="clampAttrs(key)" /></div>
              <div class="attr-value">{{ form.attrs[key] }}</div>
            </div>
          </div>
        </template>
        <div class="step-actions">
          <el-button size="large" round @click="step = 'talents'">返回</el-button>
          <el-button type="primary" size="large" round :disabled="!canCreate" @click="goToMainline" class="btn-main">选择人生主线</el-button>
        </div>
      </div>

      <div v-if="step === 'mainline'" class="step-section">
        <div class="section-icon">🎯</div>
        <div class="section-title">选择人生主线</div>
        <div class="section-desc">选择你想要专注的人生方向，或者选择"综合体验"来全面发展</div>
        <div class="mainline-cards">
          <div v-for="m in mainlines" :key="m.name" :class="['mainline-card', { selected: selectedMainline === m.name }]" @click="selectedMainline = m.name">
            <div class="mainline-icon">{{ m.icon }}</div>
            <div class="mainline-name">{{ m.name }}</div>
            <div class="mainline-desc">{{ m.desc }}</div>
          </div>
        </div>
        <div class="step-actions">
          <el-button size="large" round @click="step = 'attrs'">返回</el-button>
          <el-button type="primary" size="large" round @click="createAndEnter" :loading="creating" class="btn-main">开始人生</el-button>
        </div>
      </div>
        <div class="gender-row">
          <span class="gender-label">性别</span>
          <el-radio-group v-model="form.gender" size="large">
            <el-radio-button value="男">👦 男</el-radio-button>
            <el-radio-button value="女">👧 女</el-radio-button>
          </el-radio-group>
        </div>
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
          <div class="points-info">剩余点数：<span :class="{ warn: remainingPoints < 0 }">{{ remainingPoints }}</span></div>
          <div class="attr-list">
            <div class="attr-row" v-for="(item, key) in attrConfig" :key="key">
              <div class="attr-emoji">{{ item.emoji }}</div>
              <div class="attr-label">{{ item.label }}</div>
              <div class="attr-slider-wrap"><el-slider v-model="form.attrs[key]" :min="0" :max="10" :step="1" :show-tooltip="false" @input="clampAttrs(key)" /></div>
              <div class="attr-value">{{ form.attrs[key] }}</div>
              <div class="attr-btns">
                <el-button size="small" :icon="Minus" circle @click="adjAttr(key, -1)" :disabled="form.attrs[key] <= 0" />
                <el-button size="small" :icon="Plus" circle @click="adjAttr(key, 1)" :disabled="remainingPoints <= 0" />
              </div>
            </div>
          </div>
        </template>
        <div class="step-actions">
          <el-button size="large" round @click="step = 'talents'">返回</el-button>
          <el-button type="primary" size="large" round :disabled="!canCreate" @click="createAndEnter" :loading="creating" class="btn-main">开始人生</el-button>
        </div>
      </div>

      <div v-if="step === 'playing'" class="step-section step-playing">
        <div class="game-top-bar">
          <div class="game-header">
            <div class="game-info">
              <el-tag v-if="gameData.nickname" size="small" type="success">{{ gameData.nickname }}</el-tag>
              <el-tag size="small">{{ gameData.gender }}</el-tag>
              <el-tag size="small" type="info">{{ currentWorldName }}</el-tag>
              <el-tag size="small" type="warning">{{ gameData.age }}岁</el-tag>
            </div>
            <el-button size="small" @click="doRestart" :loading="restarting">重新开始</el-button>
          </div>
          <div class="attr-bar-horizontal">
            <div class="abh-attrs">
              <div v-for="(item, key) in currentAttrConfig" :key="key" class="abh-item">
                <span class="abh-emoji">{{ item.emoji }}</span>
                <el-progress :percentage="gameData.attrs[key] * 10" :stroke-width="10" :color="getAttrColor(gameData.attrs[key])" :format="() => gameData.attrs[key]" style="flex:1" />
              </div>
            </div>
            <div v-if="gameData.talents && gameData.talents.length" class="abh-talents">
              <span class="abh-talents-label">天赋</span>
              <el-tag v-for="t in gameData.talents" :key="t.name" :type="t.rarity === 'epic' ? 'danger' : t.rarity === 'rare' ? 'warning' : 'info'" size="small">{{ t.name }}</el-tag>
            </div>
          </div>
          <div v-if="background" class="panel intro-panel" @click="!gameStarted && !choosing && startGame()">
            <div class="panel-title">你的出生</div>
            <div class="background-text">{{ background }}</div>
            <div v-if="!gameStarted && choosing" class="loading-box">
              <el-icon class="loading-icon" :size="20"><Loading /></el-icon><span>AI正在生成你的命运...</span>
            </div>
            <div v-if="!gameStarted && !choosing" class="click-hint">点击任意处开始人生</div>
          </div>
        </div>
        <div class="game-feed-area">
          <div v-if="gameStarted" class="panel feed-panel" @click="onFeedClick">
            <div class="feed-list" ref="feedRef">
              <div v-for="(item, idx) in feedItems" :key="idx" class="feed-item">
                <div v-if="item.type === 'log'" class="feed-entry">
                  <div class="feed-age">{{ item.age }}岁</div>
                  <div class="feed-text">{{ item.text }}</div>
                  <div v-if="item.attrChange && Object.keys(item.attrChange).filter(k => item.attrChange[k] !== 0).length" class="feed-changes">
                    <span v-for="(v, k) in item.attrChange" :key="k" v-show="v !== 0" :class="['change-tag', v > 0 ? 'up' : 'down']">{{ allAttrLabels[k] || k }} {{ v > 0 ? '+' : '' }}{{ v }}</span>
                  </div>
                </div>
                <div v-if="item.type === 'event'" class="feed-event-block">
                  <div class="event-age">{{ item.event.age || gameData.age }}岁</div>
                  <div class="event-title">{{ item.event.title }}</div>
                  <div class="event-desc">{{ item.event.description }}</div>
                  <div v-if="idx === feedItems.length - 1 && pendingItems.length === 0 && !choosing" class="event-choices">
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
                    <div class="encounter-name">"{{ item.encounter.titleName }}"</div>
                    <div class="encounter-talents" v-if="item.encounter.talents">天赋：{{ item.encounter.talents }}</div>
                    <div class="encounter-summary" v-if="item.encounter.summary">{{ item.encounter.summary }}</div>
                  </div>
                </div>
              </div>
              <div v-if="pendingItems.length > 0 && !choosing" class="feed-continue">点击继续...</div>
            </div>
          </div>
          <div v-if="choosing && gameStarted && !streamShowing" class="loading-box stream-loading-bar">
            <el-icon class="loading-icon" :size="20"><Loading /></el-icon><span>命运正在抉择中...</span>
          </div>
          <div v-if="choosing && gameStarted && streamShowing" class="stream-box stream-loading-bar">
            <div class="stream-text">{{ streamText }}</div><span class="stream-cursor">▊</span>
          </div>
          <div v-if="aiLoading && !gameStarted" class="panel">
            <div v-if="streamShowing" class="stream-box"><div class="stream-text">{{ streamText }}</div><span class="stream-cursor">▊</span></div>
            <div v-else class="loading-box"><el-icon class="loading-icon" :size="20"><Loading /></el-icon><span>AI正在生成你的命运...</span></div>
          </div>
        </div>
      </div>

      <div v-if="step === 'playing' && midDrawVisible" class="mid-draw-overlay">
        <div class="mid-draw-panel">
          <div class="mid-draw-title">{{ midDrawAge }}岁 · 命运馈赠</div>
          <div class="mid-draw-sub">{{ midDrawSelected ? '你获得了新天赋' : '选择一张天赋牌' }}</div>
          <div v-if="midDrawSelected" class="mid-draw-selected">
            <div class="talent-card-wrapper selected" style="pointer-events:none">
              <div class="talent-card-flip flipped">
                <div class="tc-front"><div class="card-icon-wrapper"><div class="card-icon-main">✦</div></div></div>
                <div :class="['tc-back', midDrawSelected.negative ? 'neg-' + midDrawSelected.rarity : midDrawSelected.rarity]">
                  <div class="card-top"><div class="talent-rarity-tag">{{ talentRarityText(midDrawSelected) }}</div></div>
                  <div class="card-middle"><div class="talent-name">{{ midDrawSelected.name }}</div></div>
                  <div class="card-bottom"><div class="talent-desc">{{ midDrawSelected.desc }}</div></div>
                </div>
              </div>
            </div>
          </div>
          <div v-else class="talent-cards mid-draw-cards">
            <div v-for="(t, idx) in midDrawCards" :key="idx" :class="['talent-card-wrapper', { selected: midDrawSelectedIdx === idx }]">
              <div :class="['talent-card-flip', { flipped: t.revealed }]" @click="t.revealed ? (midDrawSelectedIdx = midDrawSelectedIdx === idx ? -1 : idx) : (t.revealed = true)">
                <div class="tc-front">
                  <div class="card-icon-wrapper"><div class="card-icon-main">✦</div><div class="card-icon-ring"></div><div class="card-icon-ring ring-2"></div></div>
                  <div class="talent-back-text">点击翻牌</div>
                </div>
                <div :class="['tc-back', t.negative ? 'neg-' + t.rarity : t.rarity]">
                  <div class="card-top"><div class="talent-rarity-tag">{{ talentRarityText(t) }}</div></div>
                  <div class="card-middle"><div class="talent-name">{{ t.name }}</div></div>
                  <div class="card-bottom"><div class="talent-desc">{{ t.desc }}</div></div>
                </div>
              </div>
              <div v-if="t.revealed && !t.refreshed && midDrawSelectedIdx !== idx" class="card-refresh-btn">
                <el-button size="small" round @click.stop="doMidRefresh(idx)" :loading="midRefreshing === idx"><el-icon><Refresh /></el-icon> 换一张</el-button>
              </div>
            </div>
          </div>
          <div class="step-actions" style="margin-top:20px">
            <el-button v-if="midDrawSelected" type="primary" size="large" round @click="midDrawVisible = false">继续人生</el-button>
            <el-button v-if="!midDrawSelected && midDrawSelectedIdx >= 0" type="primary" size="large" round @click="doMidSelect(midDrawSelectedIdx)">确认选择</el-button>
          </div>
        </div>
      </div>

      <div v-if="step === 'leaderboard'" class="step-section step-leaderboard">
        <div class="section-icon">🏆</div>
        <div class="section-title">人生排行榜</div>
        <div class="section-desc">看看其他人的人生故事</div>
        <div class="lb-filters">
          <el-radio-group v-model="leaderboardWorld" size="large" @change="onLeaderboardFilter">
            <el-radio-button value="">全部</el-radio-button>
            <el-radio-button value="modern">🏙️ 现代</el-radio-button>
            <el-radio-button value="xianxia">⚔️ 修仙</el-radio-button>
            <el-radio-button value="bazi">☯️ 八字</el-radio-button>
          </el-radio-group>
          <el-radio-group v-model="leaderboardSort" size="large" @change="onLeaderboardFilter" style="margin-left:12px">
            <el-radio-button value="score">评分</el-radio-button>
            <el-radio-button value="age">寿命</el-radio-button>
          </el-radio-group>
        </div>
        <div v-if="leaderboardLoading" class="loading-box">
          <el-icon class="loading-icon" :size="20"><Loading /></el-icon><span>加载中...</span>
        </div>
        <div v-else-if="leaderboardData.length === 0" class="lb-empty">暂无数据，快来成为第一个吧！</div>
        <div v-else class="lb-list">
          <div v-for="(item, idx) in leaderboardData" :key="item.gameId" class="lb-item">
            <div class="lb-rank">{{ getRankIcon(idx) }}</div>
            <div class="lb-info">
              <div class="lb-header">
                <span class="lb-title">{{ item.nickname || item.endingTitleName || '无名之辈' }}</span>
                <el-tag size="small" :type="item.world === 'modern' ? '' : item.world === 'xianxia' ? 'warning' : 'info'">{{ WORLD_NAMES[item.world] }}</el-tag>
                <el-tag size="small" type="info">{{ item.gender }}</el-tag>
              </div>
              <div class="lb-summary" v-if="item.endingSummary">{{ item.endingSummary }}</div>
              <div class="lb-stats">
                <span class="lb-stat">享年 <strong>{{ item.age }}岁</strong></span>
                <span class="lb-stat" v-if="item.attrs">健康 <strong>{{ item.attrs.health || 0 }}</strong></span>
                <span class="lb-stat" v-if="item.attrs">财富 <strong>{{ item.attrs.wealth || 0 }}</strong></span>
                <span class="lb-stat" v-if="item.attrs">智慧 <strong>{{ item.attrs.intelligence || 0 }}</strong></span>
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
          <el-button size="large" round @click="step = 'world'">返回</el-button>
        </div>
      </div>

      <div v-if="step === 'ending'" class="step-section step-ending">
        <div class="ending-card">
          <div class="ending-icon">🏆</div>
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
import { ref, computed, reactive, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { Loading, Minus, Plus, Refresh } from '@element-plus/icons-vue'
import {
  lifeDrawTalents, lifeRefreshTalent, lifeMidGameDraw, lifeMidGameSelect,
  lifeCreateGame, lifeFinish, lifeRestart, getLeaderboard,
} from '../api'

const tianGan = ['甲','乙','丙','丁','戊','己','庚','辛','壬','癸']
const diZhi = ['子','丑','寅','卯','辰','巳','午','未','申','酉','戌','亥']
const baziLabels = ['年柱', '月柱', '日柱', '时柱']
const baziKeys = [
  { gan: 'yearGan', zhi: 'yearZhi' },
  { gan: 'monthGan', zhi: 'monthZhi' },
  { gan: 'dayGan', zhi: 'dayZhi' },
  { gan: 'hourGan', zhi: 'hourZhi' },
]

const worlds = [
  { key: 'modern', name: '现代都市', icon: '🏙️', desc: '平凡世界，不凡人生' },
  { key: 'xianxia', name: '凡人修仙', icon: '⚔️', desc: '逆天改命，问道长生' },
  { key: 'bazi', name: '八字世界', icon: '☯️', desc: '天命所归，命由天定' },
]

const WORLD_NAMES = { modern: '现代都市', xianxia: '凡人修仙', bazi: '八字世界' }
const worldIcons = { modern: '🏙️', xianxia: '⚔️', bazi: '☯️' }
const rarityNames = { common: '普通', rare: '稀有', epic: '史诗' }
function talentRarityText(t) { return rarityNames[t.rarity] || '普通' }

const modernAttrConfig = { health: { label: '健康', emoji: '❤️' }, wealth: { label: '财富', emoji: '💰' }, intelligence: { label: '智慧', emoji: '🧠' }, family: { label: '家境', emoji: '🏠' }, appearance: { label: '颜值', emoji: '✨' } }
const xianxiaAttrConfig = { health: { label: '体质', emoji: '💪' }, strength: { label: '战力', emoji: '⚔️' }, intelligence: { label: '悟性', emoji: '🔮' }, luck: { label: '气运', emoji: '🍀' } }
const baziAttrConfig = modernAttrConfig

const allAttrLabels = { health: '健康', wealth: '财富', intelligence: '智慧', family: '家境', appearance: '颜值', money: '金钱', happiness: '幸福感', strength: '战力', luck: '气运' }

const attrConfig = computed(() => form.world === 'xianxia' ? xianxiaAttrConfig : modernAttrConfig)
const currentAttrConfig = computed(() => {
  if (!gameData.value.world) return modernAttrConfig
  if (gameData.value.world === 'xianxia') return xianxiaAttrConfig
  return baziAttrConfig
})
const currentWorldName = computed(() => WORLD_NAMES[gameData.value.world] || WORLD_NAMES[form.world] || '')
const decisionTimeline = computed(() => {
  const plainPhrases = ['平平无奇', '波澜不惊', '平淡', '平凡', '岁月静好', '平稳', '中规中矩', '按部就班', '没有遇到', '日常修炼', '修为稳步', '潜心修炼', '闭关苦修', '灵力缓缓', '流年平稳', '命理无大波动', '运势平平', '流年无冲无合', '五行调和', '命局安稳']
  return (ending.value.timeline || []).filter(t => {
    if (!t.event) return false
    return !plainPhrases.some(p => t.event.includes(p))
  })
})
const totalPoints = computed(() => form.world === 'xianxia' ? 20 : 15)
const remainingPoints = computed(() => {
  if (form.world === 'bazi') return 0
  return totalPoints.value - Object.values(form.attrs).reduce((a, b) => a + b, 0)
})
const canCreate = computed(() => {
  if (!form.gender) return false
  if (form.world === 'bazi') {
    return form.bazi.yearGan && form.bazi.yearZhi && form.bazi.monthGan && form.bazi.monthZhi && form.bazi.dayGan && form.bazi.dayZhi && form.bazi.hourGan && form.bazi.hourZhi
  }
  return remainingPoints.value === 0
})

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
const gameData = ref({ attrs: {}, talents: [], timeline: [], world: '' })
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
const mainlines = ref([])
const selectedMainline = ref('')
const mainlineLoading = ref(false)
const streamText = ref('')
const streamShowing = ref(false)
const leaderboardData = ref([])
const leaderboardLoading = ref(false)
const leaderboardWorld = ref('')
const leaderboardSort = ref('score')

function goToTalents() { step.value = 'talents'; drawnTalents.value = []; selectedTalent.value = null; selectedIdx.value = -1; drawRarity.value = ''; drawNegative.value = false }
function goToAttrs() {
  if (form.world === 'xianxia') form.attrs = { health: 0, strength: 0, intelligence: 0, luck: 0 }
  else if (form.world === 'modern') form.attrs = { health: 0, wealth: 0, intelligence: 0, family: 0, appearance: 0 }
  step.value = 'attrs'
}
function adjAttr(key, delta) { const val = form.attrs[key] + delta; if (val < 0 || val > 10) return; if (delta > 0 && remainingPoints.value <= 0) return; form.attrs[key] = val }
function clampAttrs(changedKey) { const keys = Object.keys(attrConfig.value); let total = keys.reduce((s, k) => s + form.attrs[k], 0); if (total <= totalPoints.value) return; if (changedKey && form.attrs[changedKey] > 0) { form.attrs[changedKey] -= (total - totalPoints.value); if (form.attrs[changedKey] < 0) form.attrs[changedKey] = 0 } }
function handleCardClick(idx) { if (!drawnTalents.value[idx].revealed) drawnTalents.value[idx].revealed = true; else selectedIdx.value = idx }
function handleRevealFate() { if (selectedIdx.value >= 0) selectedTalent.value = { ...drawnTalents.value[selectedIdx.value] } }
function getAttrColor(val) { if (val >= 8) return '#67c23a'; if (val >= 5) return '#409eff'; if (val >= 3) return '#e6a23c'; return '#f56c6c' }

async function fetchMainlines() {
  mainlineLoading.value = true
  try {
    const res = await getMainlines(form.world)
    if (res.code === 200) {
      mainlines.value = [
        { name: '综合体验', icon: '🌟', desc: '全面发展，体验各种人生事件' },
        ...res.data.mainlines
      ]
    }
  } catch (e) { ElMessage.error('获取主线失败') }
  mainlineLoading.value = false
}

async function goToMainline() {
  step.value = 'mainline'
  selectedMainline.value = '综合体验'
  await fetchMainlines()
}

async function doDrawTalents() {
  drawing.value = true
  try {
    const res = await lifeDrawTalents({ world: form.world })
    if (res.code === 200) { drawRarity.value = res.data.rarity; drawNegative.value = !!res.data.negative; drawnTalents.value = res.data.cards.map(t => ({ ...t, revealed: false, refreshed: false })); selectedTalent.value = null }
    else ElMessage.warning(res.msg || '抽取失败')
  } catch (e) { ElMessage.error('抽取失败') }
  drawing.value = false
}

async function refreshCard(idx) {
  refreshingIdx.value = idx
  try {
    const excludeNames = drawnTalents.value.map(t => t.name)
    const res = await lifeRefreshTalent({ world: form.world, rarity: drawRarity.value, excludeNames, isNegative: drawNegative.value })
    if (res.code === 200) drawnTalents.value[idx] = { ...res.data.card, revealed: true, refreshed: true }
    else ElMessage.warning(res.msg || '刷新失败')
  } catch (e) { ElMessage.error('刷新失败') }
  refreshingIdx.value = -1
}

async function createAndEnter() {
  creating.value = true
  try {
    const data = { world: form.world, gender: form.gender, nickname: form.nickname, talents: selectedTalent.value ? [{ name: selectedTalent.value.name, rarity: selectedTalent.value.rarity, desc: selectedTalent.value.desc }] : [], mainline: selectedMainline.value === '综合体验' ? '' : selectedMainline.value }
    if (form.world === 'bazi') data.bazi = { ...form.bazi }
    else data.attrs = { ...form.attrs }
    const res = await lifeCreateGame(data)
    if (res.code !== 200) { ElMessage.error(res.msg || '创建失败'); creating.value = false; return }
    gameData.value = res.data; step.value = 'playing'; gameStarted.value = false
    aiLoading.value = true; background.value = ''; streamText.value = ''; streamShowing.value = false
    const resp = await fetch('/api/life/init-story?stream=1', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ gameId: res.data.gameId }) })
    if (!resp.ok) { const err = await resp.json().catch(() => ({})); ElMessage.error(err.msg || '初始化失败'); aiLoading.value = false; creating.value = false; return }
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
    if (initData) { background.value = initData.background; gameData.value.timeline = [{ age: 0, event: `出生：${initData.background?.substring(0, 80)}...` }]; currentEvent.value = null }
  } catch (e) { ElMessage.error('创建失败'); aiLoading.value = false }
  creating.value = false
}

async function startGame() {
  choosing.value = true
  try {
    const prevLen = gameData.value.timeline.length
    const res = await lifeChoose({ gameId: gameData.value.gameId, choiceId: 'start' })
    if (res.code === 200) {
      gameStarted.value = true; lastResult.value = res.data; gameData.value.attrs = res.data.attrs; gameData.value.age = res.data.age; gameData.value.timeline = res.data.timeline || gameData.value.timeline
      if (res.data.isFinished) { currentEvent.value = null; step.value = 'ending'; ending.value = { finalAttrs: res.data.attrs, timeline: gameData.value.timeline, ending: {} }; endingLoading.value = true; try { const finRes = await lifeFinish({ gameId: gameData.value.gameId }); if (finRes.code === 200) ending.value = finRes.data } catch (e) {} endingLoading.value = false }
      else { buildPendingItems(res.data, prevLen); revealNext() }
    } else ElMessage.error(res.msg || '启动失败')
  } catch (e) { ElMessage.error('启动失败') }
  choosing.value = false
}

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
    lastResult.value = resData; gameData.value.attrs = resData.attrs; gameData.value.age = resData.age; gameData.value.timeline = resData.timeline || gameData.value.timeline
    if (resData.isFinished) {
      gameData.value.isFinished = true; currentEvent.value = null; step.value = 'ending'
      ending.value = { finalAttrs: resData.attrs, timeline: gameData.value.timeline, ending: {} }; endingLoading.value = true
      try { const finRes = await lifeFinish({ gameId: gameData.value.gameId }); if (finRes.code === 200) ending.value = finRes.data } catch (e) {}
      endingLoading.value = false
    } else if (resData.shouldDrawTalent) { buildPendingItems(resData, prevLen); revealNext(); await triggerMidDraw(resData.shouldDrawTalent) }
    else { buildPendingItems(resData, prevLen); revealNext() }
  } catch (e) { ElMessage.error('请求失败') }
  choosing.value = false
}

async function triggerMidDraw(age) {
  try {
    const res = await lifeMidGameDraw({ gameId: gameData.value.gameId, age })
    if (res.code === 200) { midDrawAge.value = age; midDrawRarity.value = res.data.rarity; midDrawNegative.value = !!res.data.negative; midDrawCards.value = res.data.cards.map(t => ({ ...t, revealed: false, refreshed: false })); midDrawSelected.value = null; midDrawSelectedIdx.value = -1; midDrawVisible.value = true }
  } catch (e) {}
}

async function doMidRefresh(idx) {
  midRefreshing.value = idx
  try { const excludeNames = midDrawCards.value.map(t => t.name); const res = await lifeRefreshTalent({ world: gameData.value.world, rarity: midDrawRarity.value, excludeNames, isNegative: midDrawNegative.value }); if (res.code === 200) midDrawCards.value[idx] = { ...res.data.card, revealed: true, refreshed: true }; else ElMessage.warning(res.msg || '刷新失败') } catch (e) { ElMessage.error('刷新失败') }
  midRefreshing.value = -1
}

async function doMidSelect(idx) {
  const talent = midDrawCards.value[idx]
  try { const res = await lifeMidGameSelect({ gameId: gameData.value.gameId, age: midDrawAge.value, talent: { name: talent.name, rarity: talent.rarity, desc: talent.desc } }); if (res.code === 200) { midDrawSelected.value = talent; gameData.value.talents = res.data.talents } else ElMessage.warning(res.msg || '选择失败') } catch (e) { ElMessage.error('选择失败') }
}

async function doRestart() {
  restarting.value = true
  try { const res = await lifeRestart({ gameId: gameData.value.gameId }); if (res.code === 200) { step.value = 'world'; resetForm() } else ElMessage.error(res.msg) } catch (e) { ElMessage.error('重启失败') }
  restarting.value = false
}

function startOver() { step.value = 'world'; resetForm() }
function resetForm() {
  form.world = ''; form.gender = '男'; form.nickname = form.nickname; form.attrs = { health: 0, wealth: 0, intelligence: 0, family: 0, appearance: 0 }; form.bazi = { yearGan: '', yearZhi: '', monthGan: '', monthZhi: '', dayGan: '', dayZhi: '', hourGan: '', hourZhi: '' }
  drawnTalents.value = []; selectedTalent.value = null; selectedIdx.value = -1; drawRarity.value = ''; gameData.value = { attrs: {}, talents: [], timeline: [], world: '' }; background.value = ''; currentEvent.value = null; lastResult.value = null; ending.value = { ending: {}, finalAttrs: {}, timeline: [] }; gameStarted.value = false; feedItems.value = []; pendingItems.value = []
}

function buildPendingItems(data, prevLen) {
  const items = []; const newEntries = (data.timeline || []).slice(prevLen)
  for (const entry of newEntries) items.push({ type: 'log', age: entry.age, text: entry.event, attrChange: entry.attrChange || {} })
  if (data.encounter) items.push({ type: 'encounter', encounter: data.encounter })
  if (data.nextEvent) items.push({ type: 'event', event: data.nextEvent })
  pendingItems.value = items
}

function revealNext() { if (pendingItems.value.length === 0) return; const item = pendingItems.value.shift(); feedItems.value.push(item); scrollFeed() }
function onFeedClick() { if (pendingItems.value.length > 0 && !choosing.value) revealNext() }
function scrollFeed() { nextTick(() => { const el = feedRef.value; if (el) el.scrollTop = el.scrollHeight }) }

async function goToLeaderboard() {
  step.value = 'leaderboard'
  await fetchLeaderboard()
}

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

function onLeaderboardFilter() { fetchLeaderboard() }

function getRankIcon(idx) {
  if (idx === 0) return '🥇'
  if (idx === 1) return '🥈'
  if (idx === 2) return '🥉'
  return `${idx + 1}`
}
</script>

<style scoped>
.life-page { min-height: 100vh; height: 100%; background: linear-gradient(135deg, #f8fafc 0%, #eef2ff 50%, #e0e7ff 100%); padding: 0; width: 100%; position: relative; }
.life-page::before { content: ''; position: absolute; top: 0; left: 0; right: 0; bottom: 0; background: url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%236366f1' fill-opacity='0.03'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E"); pointer-events: none; }
.life-container { max-width: 960px; margin: 0 auto; padding: 36px 32px; display: flex; align-items: flex-start; justify-content: center; position: relative; z-index: 1; }
.step-section { width: 100%; text-align: center; padding-top: 0; }
.section-icon { font-size: 64px; margin-bottom: 20px; }
.section-title { font-size: 36px; font-weight: 800; color: #1e293b; margin-bottom: 24px; }
.section-desc { font-size: 18px; color: #64748b; margin-bottom: 40px; }
.nickname-row { display: flex; justify-content: center; margin-bottom: 32px; }
.nickname-row :deep(.el-input__wrapper) { border-radius: 12px; }
.world-cards { display: flex; gap: 24px; justify-content: center; margin-bottom: 40px; flex-wrap: wrap; }
.world-card { width: 220px; padding: 40px 24px; border-radius: 20px; background: #fff; border: 2px solid #e2e8f0; cursor: pointer; transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1); box-shadow: 0 1px 3px rgba(0,0,0,0.04); }
.world-card:hover { border-color: #a5b4fc; transform: translateY(-8px) scale(1.02); box-shadow: 0 20px 40px rgba(99,102,241,0.15); }
.world-card.selected { border-color: #6366f1; background: #f5f3ff; box-shadow: 0 20px 40px rgba(99,102,241,0.2); transform: translateY(-4px); }
.world-icon { font-size: 56px; margin-bottom: 16px; }
.world-name { font-size: 22px; font-weight: 700; color: #1e293b; margin-bottom: 10px; }
.world-desc { font-size: 15px; color: #64748b; }
.step-actions { display: flex; gap: 14px; justify-content: center; margin-top: 48px; flex-wrap: wrap; }
.btn-main { min-width: 200px; background: linear-gradient(135deg, #6366f1, #4f46e5) !important; border: none !important; font-weight: 700; font-size: 18px; padding: 14px 36px; box-shadow: 0 8px 24px rgba(99,102,241,0.3); transition: all 0.3s; }
.btn-main:hover { transform: translateY(-2px); box-shadow: 0 12px 32px rgba(99,102,241,0.4); }
.btn-main:disabled { opacity: 0.5; transform: none; box-shadow: none; }
.talent-cards { display: flex; gap: 24px; justify-content: center; margin: 32px 0; flex-wrap: wrap; min-height: 320px; padding-top: 20px; }
.talent-card-wrapper { display: flex; flex-direction: column; align-items: center; gap: 12px; transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1); position: relative; }
.talent-card-wrapper.selected { transform: translateY(-12px) scale(1.02); }
.talent-card-wrapper.selected .talent-card-flip { box-shadow: 0 0 0 2px #fff, 0 0 0 4px #6366f1, 0 0 20px rgba(99,102,241,0.4), 0 20px 60px rgba(99,102,241,0.2); }
.talent-card-wrapper.selected::after { content: '✓'; position: absolute; top: -8px; right: -8px; width: 28px; height: 28px; background: linear-gradient(135deg, #6366f1, #4f46e5); color: #fff; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 14px; font-weight: 700; box-shadow: 0 4px 12px rgba(99,102,241,0.4); z-index: 10; }
.card-refresh-btn { margin-top: 4px; }
.card-refresh-btn .el-button { background: linear-gradient(135deg, #f5f3ff, #eef2ff); border-color: #c4b5fd; color: #6366f1; font-weight: 600; }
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
.tc-back.common { background: linear-gradient(135deg, #9ca3af, #6b7280); border: 2px solid #9ca3af; }
.tc-back.rare { background: linear-gradient(135deg, #fcd34d, #f59e0b, #b45309, #f59e0b); border: 2px solid #fbbf24; box-shadow: 0 0 24px rgba(251,191,36,0.5); position: relative; overflow: hidden; }
.tc-back.rare::before { content: ''; position: absolute; top: -50%; left: -50%; width: 200%; height: 200%; background: radial-gradient(circle, rgba(255,255,255,0.4) 0%, transparent 60%); animation: rare-glow 2s ease-in-out infinite; pointer-events: none; }
@keyframes rare-glow { 0%, 100% { transform: translate(0, 0); opacity: 0.5; } 50% { transform: translate(10%, 10%); opacity: 1; } }
.tc-back.epic { background: linear-gradient(160deg, #8b5cf6 0%, #ec4899 40%, #ffffff 100%); border: 2px solid #d8b4fe; box-shadow: 0 0 30px rgba(168,85,247,0.5); position: relative; overflow: hidden; }
.tc-back.epic::before { content: ''; position: absolute; top: -50%; left: -50%; width: 200%; height: 200%; background: linear-gradient(to bottom right, transparent 40%, rgba(255,255,255,0.3) 45%, rgba(255,255,255,0.6) 50%, rgba(255,255,255,0.3) 55%, transparent 60%); animation: epic-shine 3s ease-in-out infinite; pointer-events: none; }
@keyframes epic-shine { 0% { transform: translateX(-100%) translateY(-100%) rotate(30deg); } 100% { transform: translateX(100%) translateY(100%) rotate(30deg); } }
.tc-back.neg-common { background: linear-gradient(160deg, #4a1c1c 0%, #6b2c2c 50%, #3d1515 100%); border: 2px solid #8b3a3a; box-shadow: 0 4px 20px rgba(139,58,58,0.3); }
.tc-back.neg-rare { background: linear-gradient(160deg, #2d0a0a 0%, #7f1d1d 35%, #4a0e0e 70%, #1a0505 100%); border: 2px solid #dc2626; box-shadow: 0 0 30px rgba(220,38,38,0.4), inset 0 0 15px rgba(220,38,38,0.1); position: relative; overflow: hidden; }
.tc-back.neg-epic { background: linear-gradient(160deg, #0a0000 0%, #450a0a 25%, #7f1d1d 50%, #450a0a 75%, #0a0000 100%); border: 2px solid #f87171; box-shadow: 0 0 40px rgba(248,113,113,0.5), 0 0 80px rgba(220,38,38,0.2), inset 0 0 30px rgba(185,28,28,0.3); position: relative; overflow: hidden; }
.talent-rarity-tag { font-size: 11px; color: rgba(255,255,255,0.95); margin-bottom: 8px; letter-spacing: 3px; font-weight: 600; text-shadow: 0 2px 4px rgba(0,0,0,0.4); padding: 3px 10px; background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.2); border-radius: 4px; backdrop-filter: blur(4px); }
.talent-name { font-size: 24px; font-weight: 800; color: #fff; text-shadow: 0 2px 8px rgba(0,0,0,0.4); letter-spacing: 1px; text-align: center; }
.talent-desc { font-size: 13px; color: rgba(255,255,255,0.92); line-height: 1.6; text-shadow: 0 1px 3px rgba(0,0,0,0.3); text-align: center; padding: 0 10px; margin-top: auto; }
.draw-hint { color: #94a3b8; font-size: 18px; padding: 48px; }
.talent-bar { display: flex; align-items: center; gap: 12px; justify-content: center; margin-bottom: 28px; flex-wrap: wrap; }
.talent-bar-label { font-size: 18px; color: #64748b; }
.gender-row { display: flex; align-items: center; gap: 24px; justify-content: center; margin-bottom: 32px; }
.gender-label { font-size: 18px; color: #64748b; }
.bazi-section { max-width: 560px; margin: 0 auto 28px; }
.bazi-title { font-size: 20px; font-weight: 700; color: #6366f1; margin-bottom: 20px; }
.bazi-label { font-size: 16px; color: #64748b; text-align: right; padding-top: 12px; }
.points-info { font-size: 20px; color: #6366f1; margin-bottom: 28px; font-weight: 600; }
.points-info .warn { color: #ef4444; }
.attr-list { max-width: 560px; margin: 0 auto; display: flex; flex-direction: column; gap: 20px; }
.attr-row { display: flex; align-items: center; gap: 14px; }
.attr-emoji { font-size: 28px; width: 40px; text-align: center; }
.attr-label { font-size: 18px; color: #334155; width: 56px; text-align: right; font-weight: 500; }
.attr-slider-wrap { flex: 1; }
.attr-value { font-size: 24px; font-weight: 800; color: #6366f1; width: 36px; text-align: center; }
.attr-btns { display: flex; gap: 8px; }
.step-playing { display: flex; flex-direction: column; min-height: calc(100vh - 72px); }
.game-top-bar { padding-top: 12px; padding-bottom: 4px; background: linear-gradient(135deg, #f8fafc 0%, #eef2ff 50%, #e0e7ff 100%); }
.game-header { display: flex; justify-content: space-between; align-items: center; background: #fff; border-radius: 16px; padding: 18px 28px; margin-bottom: 16px; border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.04); }
.game-info { display: flex; align-items: center; gap: 12px; }
.attr-bar-horizontal { background: #fff; border-radius: 16px; padding: 16px 24px; margin-bottom: 16px; border: 1px solid #e2e8f0; box-shadow: 0 1px 3px rgba(0,0,0,0.04); }
.abh-attrs { display: flex; align-items: center; gap: 18px; flex-wrap: wrap; }
.abh-item { display: flex; align-items: center; gap: 8px; min-width: 160px; }
.abh-emoji { font-size: 18px; }
.abh-item :deep(.el-progress) { flex: 1; }
.abh-item :deep(.el-progress__text) { font-size: 14px !important; color: #6366f1; }
.abh-item :deep(.el-progress-bar__outer) { background: #f1f5f9; }
.abh-talents { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin-top: 10px; padding-top: 10px; border-top: 1px solid #f1f5f9; }
.abh-talents-label { font-size: 13px; color: #94a3b8; font-weight: 600; }
.game-feed-area { flex: 1; }
.panel { background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 24px; box-shadow: 0 1px 3px rgba(0,0,0,0.04); }
.panel-title { font-size: 16px; font-weight: 600; color: #64748b; margin-bottom: 16px; text-transform: uppercase; letter-spacing: 1px; }
.intro-panel { text-align: left; cursor: pointer; transition: all 0.3s; margin-bottom: 0; }
.intro-panel:hover { background: #f8fafc; }
.intro-panel .background-text { font-size: 15px; color: #334155; line-height: 1.7; max-height: 80px; overflow-y: auto; }
.click-hint { margin-top: 32px; text-align: center; color: #94a3b8; font-size: 16px; animation: pulse-hint 2s ease-in-out infinite; }
@keyframes pulse-hint { 0%, 100% { opacity: 0.5; } 50% { opacity: 1; } }
.feed-panel { padding: 0; cursor: pointer; }
.feed-list { padding: 24px; }
.feed-item { margin-bottom: 24px; animation: fadeInUp 0.5s ease; }
@keyframes fadeInUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
.feed-entry { padding: 18px 22px; background: #f8fafc; border-radius: 14px; border-left: 4px solid #6366f1; }
.feed-age { font-size: 14px; color: #6366f1; font-weight: 700; margin-bottom: 8px; text-transform: uppercase; letter-spacing: 1px; }
.feed-text { font-size: 16px; color: #334155; line-height: 1.8; }
.feed-changes { margin-top: 12px; display: flex; gap: 10px; flex-wrap: wrap; }
.feed-event-block { padding: 22px; background: linear-gradient(135deg, #f5f3ff, #eef2ff); border-radius: 16px; border: 1px solid #e0e7ff; }
.feed-continue { text-align: center; color: #94a3b8; font-size: 16px; padding: 20px; animation: pulse-hint 2s ease-in-out infinite; }
.feed-choice { display: flex; align-items: center; gap: 14px; justify-content: flex-end; animation: fadeInUp 0.4s ease; }
.choice-bubble { display: inline-block; background: linear-gradient(135deg, #6366f1, #4f46e5); color: #fff; padding: 10px 20px; border-radius: 16px 16px 4px 16px; font-size: 15px; font-weight: 600; max-width: 80%; word-break: break-all; box-shadow: 0 4px 12px rgba(99,102,241,0.3); }
.change-tag { font-size: 14px; padding: 6px 12px; border-radius: 8px; font-weight: 600; }
.change-tag.up { background: #f0fdf4; color: #16a34a; }
.change-tag.down { background: #fef2f2; color: #dc2626; }
.event-age { font-size: 14px; color: #6366f1; margin-bottom: 8px; font-weight: 700; text-transform: uppercase; letter-spacing: 1px; }
.event-title { font-size: 26px; font-weight: 800; color: #1e293b; margin-bottom: 14px; }
.event-desc { font-size: 17px; color: #475569; line-height: 1.9; margin-bottom: 24px; white-space: pre-wrap; }
.event-choices { display: flex; flex-direction: column; gap: 14px; }
.choice-btn { display: flex; align-items: center; gap: 16px; padding: 18px 24px; border: 1px solid #e2e8f0; border-radius: 14px; cursor: pointer; font-size: 17px; transition: all 0.3s; background: #fff; }
.choice-btn:hover { border-color: #6366f1; background: #f5f3ff; transform: translateX(8px); }
.choice-id { font-size: 14px; font-weight: 800; color: #6366f1; background: #eef2ff; padding: 6px 14px; border-radius: 8px; }
.choice-text { color: #334155; }
.loading-box { display: flex; align-items: center; gap: 12px; justify-content: center; padding: 28px; color: #64748b; font-size: 17px; }
.loading-icon { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.mid-draw-overlay { position: fixed; top: 0; left: 0; right: 0; bottom: 0; background: rgba(0,0,0,0.7); z-index: 1000; display: flex; align-items: center; justify-content: center; }
.mid-draw-panel { background: #fff; border-radius: 16px; padding: 32px; max-width: 780px; width: 90%; text-align: center; }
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
  .life-container { padding: 20px 16px; }
  .section-icon { font-size: 48px; }
  .section-title { font-size: 24px; margin-bottom: 16px; }
  .section-desc { font-size: 15px; margin-bottom: 24px; }
  .world-cards { gap: 16px; }
  .world-card { width: 100%; padding: 24px 20px; }
  .world-icon { font-size: 40px; }
  .world-name { font-size: 18px; }
  .talent-cards { gap: 12px; min-height: auto; padding-top: 10px; }
  .talent-card-flip { width: 100px; height: 140px; }
  .talent-name { font-size: 14px; }
  .talent-desc { font-size: 10px; }
  .talent-rarity-tag { font-size: 9px; letter-spacing: 1px; padding: 2px 6px; }
  .talent-cards-selected { margin: 24px 0; }
  .talent-selected-card { width: 120px; height: 168px; transform: scale(1); }
  .attr-row { flex-wrap: wrap; gap: 8px; }
  .attr-emoji { font-size: 22px; width: 32px; }
  .attr-label { font-size: 14px; width: 48px; }
  .attr-value { font-size: 18px; width: 30px; }
  .attr-slider-wrap { min-width: 120px; }
  .attr-btns { flex-wrap: wrap; }
  .gender-row { flex-wrap: wrap; gap: 12px; }
  .bazi-label { font-size: 13px; text-align: center; padding-top: 8px; }
  .bazi-title { font-size: 17px; }
  .game-header { padding: 14px 20px; flex-wrap: wrap; gap: 8px; }
  .game-info { flex-wrap: wrap; }
  .abh-attrs { flex-direction: column; gap: 10px; }
  .abh-item { min-width: unset; width: 100%; }
  .panel { padding: 16px; }
  .intro-panel .background-text { max-height: 200px; }
  .event-title { font-size: 20px; }
  .event-desc { font-size: 15px; }
  .choice-btn { padding: 14px 18px; font-size: 15px; }
  .ending-card { padding: 32px 20px; }
  .ending-icon { font-size: 48px; }
  .ending-title { font-size: 24px; }
  .ending-name { font-size: 18px; }
  .score-num { font-size: 40px; }
  .score-unit { font-size: 18px; }
  .ending-summary { font-size: 15px; }
  .ending-personality { font-size: 14px; padding: 16px; }
  .final-attrs { gap: 10px; }
  .fa-item { font-size: 14px; padding: 10px 14px; }
  .fa-emoji { font-size: 18px; }
  .btn-main { min-width: unset; width: 100%; font-size: 16px; padding: 12px 24px; }
  .btn-leaderboard { width: 100%; }
  .lb-item { flex-wrap: wrap; padding: 16px; }
  .lb-rank { font-size: 22px; min-width: 36px; }
  .lb-title { font-size: 16px; }
  .lb-stats { gap: 10px; }
  .lb-score-num { font-size: 24px; }
  .feed-encounter { padding: 14px 16px; }
  .encounter-icon { font-size: 28px; }
  .encounter-name { font-size: 16px; }
  .step-actions { margin-top: 32px; flex-direction: column; align-items: stretch; }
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
.btn-leaderboard { background: #fff !important; border: 2px solid #f59e0b !important; color: #f59e0b !important; font-weight: 700; }
.btn-leaderboard:hover { background: #fffbeb !important; }
.lb-filters { display: flex; gap: 12px; justify-content: center; margin-bottom: 28px; flex-wrap: wrap; }
.lb-empty { text-align: center; color: #94a3b8; font-size: 18px; padding: 60px 0; }
.lb-list { display: flex; flex-direction: column; gap: 14px; margin-bottom: 32px; }
.lb-item { display: flex; align-items: center; gap: 16px; background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 20px 24px; transition: all 0.3s; }
.lb-item:hover { border-color: #a5b4fc; box-shadow: 0 8px 24px rgba(99,102,241,0.1); }
.lb-item:nth-child(1) { border-color: #fbbf24; background: linear-gradient(135deg, #fffbeb, #fef3c7); }
.lb-item:nth-child(2) { border-color: #9ca3af; background: linear-gradient(135deg, #f9fafb, #f3f4f6); }
.lb-item:nth-child(3) { border-color: #d97706; background: linear-gradient(135deg, #fff7ed, #fed7aa); }
.lb-rank { font-size: 28px; font-weight: 900; color: #6366f1; min-width: 48px; text-align: center; }
.lb-info { flex: 1; min-width: 0; }
.lb-header { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; flex-wrap: wrap; }
.lb-title { font-size: 18px; font-weight: 700; color: #1e293b; }
.lb-summary { font-size: 14px; color: #64748b; margin-bottom: 8px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.lb-stats { display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
.lb-stat { font-size: 14px; color: #94a3b8; }
.lb-stat strong { color: #6366f1; font-weight: 700; }
.lb-talents { display: flex; gap: 4px; }
.lb-score { text-align: center; min-width: 64px; }
.lb-score-num { font-size: 32px; font-weight: 900; color: #6366f1; }
.lb-score-label { font-size: 14px; color: #94a3b8; display: block; }
.feed-encounter { display: flex; gap: 14px; padding: 18px 22px; background: linear-gradient(135deg, #fef3c7, #fff7ed); border-radius: 14px; border: 1px solid #fbbf24; animation: fadeInUp 0.5s ease; }
.encounter-icon { font-size: 36px; flex-shrink: 0; }
.encounter-content { flex: 1; }
.encounter-label { font-size: 12px; color: #d97706; font-weight: 700; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 6px; }
.encounter-name { font-size: 18px; font-weight: 800; color: #92400e; margin-bottom: 4px; }
.encounter-talents { font-size: 13px; color: #b45309; margin-bottom: 4px; }
.encounter-summary { font-size: 14px; color: #78350f; line-height: 1.6; }

@media (max-width: 375px) {
  .section-title { font-size: 20px; }
  .talent-card-flip { width: 85px; height: 119px; }
  .talent-selected-card { width: 100px; height: 140px; }
  .talent-name { font-size: 12px; }
  .talent-desc { font-size: 9px; }
}
</style>
