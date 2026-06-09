<template>
  <div class="pane-wrap">
    <div class="filter-bar">
      <el-input v-model="filters.gameId" placeholder="搜索 GameID" clearable style="width:200px" @clear="loadList" prefix-icon="🔍" />
      <el-input v-model="filters.ip" placeholder="搜索 IP" clearable style="width:150px" @clear="loadList" prefix-icon="🔍" />
      <el-input v-model="filters.deviceId" placeholder="搜索设备ID" clearable style="width:180px" @clear="loadList" prefix-icon="🔍" />
      <el-select v-model="filters.world" placeholder="世界" clearable style="width:110px" @change="loadList">
        <el-option label="现代都市" value="modern" /><el-option label="凡人修仙" value="xianxia" /><el-option label="八字世界" value="bazi" />
      </el-select>
      <el-select v-model="filters.isFinished" placeholder="状态" clearable style="width:110px" @change="loadList">
        <el-option label="进行中" value="0" /><el-option label="已结束" value="1" />
      </el-select>
      <el-button type="primary" @click="loadList" class="filter-btn">查询</el-button>
      <div class="filter-stat">共 {{ total }} 条记录</div>
    </div>
    <el-table :data="list" size="small" v-loading="loading" class="data-table">
      <el-table-column prop="id" label="ID" width="55" align="center" />
      <el-table-column prop="gameId" label="GameID" width="260" show-overflow-tooltip>
        <template #default="{row}"><span class="mono-text">{{ row.gameId }}</span></template>
      </el-table-column>
      <el-table-column prop="ip" label="IP" width="120" show-overflow-tooltip>
        <template #default="{row}"><span class="mono-text">{{ row.ip || '-' }}</span></template>
      </el-table-column>
      <el-table-column prop="deviceId" label="设备ID" width="160" show-overflow-tooltip>
        <template #default="{row}"><span class="mono-text">{{ row.deviceId || '-' }}</span></template>
      </el-table-column>
      <el-table-column prop="world" label="世界" width="80" align="center">
        <template #default="{row}">
          <span :class="['world-dot', row.world]"></span>
          {{ worldLabel(row.world) }}
        </template>
      </el-table-column>
      <el-table-column prop="nickname" label="昵称" width="90">
        <template #default="{row}"><span class="nickname-text">{{ row.nickname || '-' }}</span></template>
      </el-table-column>
      <el-table-column prop="gender" label="性别" width="50" align="center" />
      <el-table-column prop="age" label="年龄" width="60" align="center">
        <template #default="{row}"><span class="age-text">{{ row.age }}岁</span></template>
      </el-table-column>
      <el-table-column label="状态" width="80" align="center">
        <template #default="{row}">
          <span :class="['status-badge', row.is_finished ? 'finished' : 'ongoing']">
            {{ row.is_finished ? '已结束' : '进行中' }}
          </span>
        </template>
      </el-table-column>
      <el-table-column prop="score" label="评分" width="60" align="center">
        <template #default="{row}">
          <span v-if="row.score" :class="['score-text', row.score >= 70 ? 'high' : row.score >= 40 ? 'mid' : 'low']">{{ row.score }}</span>
          <span v-else class="score-text low">-</span>
        </template>
      </el-table-column>
      <el-table-column prop="ending_title_name" label="称号" min-width="110" show-overflow-tooltip>
        <template #default="{row}"><span v-if="row.ending_title_name" class="title-name">「{{ row.ending_title_name }}」</span><span v-else style="color:#cbd5e1">-</span></template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="145">
        <template #default="{row}"><span class="time-text">{{ formatTime(row.created_at) }}</span></template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right" align="center">
        <template #default="{row}">
          <el-button link type="primary" size="small" @click="openDetail(row)">详情</el-button>
          <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <div class="pager-bar">
      <el-pagination small background layout="prev,pager,next,total" :total="total" :page-size="pageSize" v-model:current-page="page" @current-change="loadList" />
    </div>

    <el-dialog v-model="detailVisible" title="游戏详情" width="720px" destroy-on-close class="detail-dialog">
      <template v-if="detail">
        <div class="detail-header">
          <div class="detail-avatar">{{ detail.gender }}</div>
          <div class="detail-identity">
            <div class="detail-nickname">{{ detail.nickname || '无名之辈' }}</div>
            <div class="detail-meta">
              <span :class="['world-dot', detail.world]"></span>{{ worldLabel(detail.world) }}
              <span class="meta-sep">·</span>{{ detail.age }}岁
              <span class="meta-sep">·</span>
              <span :class="['status-badge', detail.is_finished ? 'finished' : 'ongoing']">
                {{ detail.is_finished ? '已结束' : '进行中' }}
              </span>
            </div>
          </div>
          <div v-if="detail.score" class="detail-score">
            <div :class="['score-circle', detail.score >= 70 ? 'high' : detail.score >= 40 ? 'mid' : 'low']">
              {{ detail.score }}
            </div>
            <div class="score-label">评分</div>
          </div>
        </div>
        <el-descriptions :column="2" border size="small" class="detail-desc">
          <el-descriptions-item label="GameID"><span class="mono-text">{{ detail.gameId }}</span></el-descriptions-item>
          <el-descriptions-item label="IP"><span class="mono-text">{{ detail.ip || '-' }}</span></el-descriptions-item>
          <el-descriptions-item label="设备ID"><span class="mono-text">{{ detail.deviceId || '-' }}</span></el-descriptions-item>
          <el-descriptions-item label="性别">{{ detail.gender }}</el-descriptions-item>
          <el-descriptions-item label="称号">{{ detail.ending_title_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="属性" :span="2">
            <div class="attr-grid">
              <div v-for="(val, key) in detail.attrs" :key="key" class="attr-item">
                <span class="attr-label">{{ attrLabel(key) }}</span>
                <span :class="['attr-val', typeof val === 'number' && val < 0 ? 'neg' : typeof val === 'number' && val > 0 ? 'pos' : '']">{{ typeof val === 'number' ? val : val }}</span>
              </div>
              <span v-if="!detail.attrs || !Object.keys(detail.attrs).length" style="color:#cbd5e1">-</span>
            </div>
          </el-descriptions-item>
          <el-descriptions-item label="天赋" :span="2">
            <el-tag v-for="t in (detail.talents||[])" :key="t.name||t" size="small" effect="plain" round style="margin:2px 4px 2px 0">{{ t.name || t }}</el-tag>
            <span v-if="!detail.talents || !detail.talents.length" style="color:#cbd5e1">-</span>
          </el-descriptions-item>
          <el-descriptions-item label="人生状态" :span="2">
            <div class="life-state-section">
              <div v-if="allStatusTags.length" class="state-tags">
                <span class="state-label">状态：</span>
                <el-tag v-for="tag in allStatusTags" :key="tag" :type="statusTagType(tag)" size="small" effect="plain" style="margin:2px 4px 2px 0">{{ statusLabel(tag) }}</el-tag>
              </div>
              <div v-if="detail.life_state && detail.life_state.met_encounters && Object.keys(detail.life_state.met_encounters).length" class="state-tags">
                <span class="state-label">偶遇：</span>
                <el-tag v-for="(enc, eid) in detail.life_state.met_encounters" :key="eid" type="info" size="small" effect="plain" style="margin:2px 4px 2px 0">{{ enc.nickname || eid }} ({{ enc.first_meet_age }}岁相遇)</el-tag>
              </div>
              <div v-if="detail.life_state && detail.life_state.karma !== undefined" class="state-tags">
                <span class="state-label">业力：</span>
                <span :class="['attr-val', detail.life_state.karma > 0 ? 'pos' : detail.life_state.karma < 0 ? 'neg' : '']">{{ detail.life_state.karma }}</span>
              </div>
              <div v-if="hasOtherLifeState" class="state-tags">
                <span class="state-label">其他：</span>
                <span v-for="(val, key) in otherLifeState" :key="key" class="other-state-item">{{ key }}：{{ typeof val === 'object' ? JSON.stringify(val) : val }}</span>
              </div>
              <span v-if="!detail.life_state" style="color:#cbd5e1">-</span>
            </div>
          </el-descriptions-item>
        </el-descriptions>
        <div class="timeline-section">
          <div class="timeline-title">人生时间线</div>
          <el-timeline v-if="detail.timeline" class="detail-timeline">
            <el-timeline-item v-for="(t,i) in detail.timeline" :key="i" :timestamp="t.age+'岁'" placement="top" :hollow="!isKeyEvent(t)">
              <div class="tl-event">{{ t.event }}</div>
              <div v-if="t.attrChange && Object.keys(t.attrChange).filter(k=>t.attrChange[k]!==0).length" class="tl-changes">
                <span v-for="(v,k) in t.attrChange" :key="k" v-show="v!==0" :class="['change-tag', v>0?'up':'down']">{{ attrLabel(k) }} {{ v>0?'+':'' }}{{ v }}</span>
              </div>
            </el-timeline-item>
          </el-timeline>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { listGames, getGame, deleteGame } from '../../api/admin'
import { getTags } from '../../api'
import { ElMessage, ElMessageBox } from 'element-plus'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const filters = reactive({ world: '', isFinished: '', gameId: '', ip: '', deviceId: '' })

const detailVisible = ref(false)
const detail = ref(null)

const tagMap = ref({})
const attrLabelMap = { health:'健康', wealth:'家境', intelligence:'智慧', family:'亲情', social:'人缘', appearance:'颜值', money:'金钱', happiness:'幸福', strength:'战力', luck:'气运' }

onMounted(async () => {
  loadList()
  try { const res = await getTags(); if (res.code === 200) tagMap.value = res.data || {} } catch (e) {}
})

function worldLabel(w) { return { modern:'现代', xianxia:'修仙', bazi:'八字' }[w] || w }

function formatTime(t) {
  if (!t) return '-'
  return String(t).replace('T', ' ').substring(0, 16)
}

function isKeyEvent(t) {
  const plain = ['平淡','生活费','时光飞逝','悄然流逝','平平无奇','波澜不惊']
  return !plain.some(p => (t.event || '').includes(p))
}

function attrLabel(k) { return attrLabelMap[k] || tagMap.value[k] || k }

const STATUS_CN = {}

function statusLabel(tag) { return tagMap.value[tag] || STATUS_CN[tag] || tag }

function statusTagType(tag) {
  if (['married', 'in_love', 'has_child', 'has_job', 'retired', 'brave', 'popular', 'social_butterfly', 'has_friend'].includes(tag)) return 'success'
  if (['divorced', 'unemployed', 'dropped_out', 'sick', 'injured', 'bullied', 'tired', 'weak', 'lonely', 'depressed', 'alcoholic', 'fugitive'].includes(tag)) return 'danger'
  if (['pregnant', 'vocational', 'gamer', 'rich', 'poor', 'celebrity'].includes(tag)) return 'warning'
  return 'info'
}

const allStatusTags = computed(() => {
  if (!detail.value || !detail.value.life_state) return []
  const ls = detail.value.life_state
  const tags = [...(ls.player_tags || [])]
  for (const [k, v] of Object.entries(ls)) {
    if (k === 'player_tags' || k === 'met_encounters' || k === 'karma') continue
    if (v === true && !tags.includes(k)) tags.push(k)
  }
  return tags
})

const hasOtherLifeState = computed(() => {
  if (!detail.value || !detail.value.life_state) return false
  const ls = detail.value.life_state
  const skip = ['player_tags', 'met_encounters', 'karma']
  for (const k of Object.keys(ls)) {
    if (skip.includes(k) || ls[k] === true || typeof ls[k] === 'object') continue
    if (!tagMap.value[k]) return true
  }
  return false
})

const otherLifeState = computed(() => {
  if (!detail.value || !detail.value.life_state) return {}
  const ls = detail.value.life_state
  const skip = ['player_tags', 'met_encounters', 'karma']
  const result = {}
  for (const [k, v] of Object.entries(ls)) {
    if (skip.includes(k) || v === true || typeof v === 'object' || tagMap.value[k]) continue
    result[k] = v
  }
  return result
})

async function loadList() {
  loading.value = true
  const params = { page: page.value, pageSize }
  if (filters.world) params.world = filters.world
  if (filters.isFinished !== '') params.isFinished = filters.isFinished
  if (filters.gameId) params.gameId = filters.gameId.trim()
  if (filters.ip) params.ip = filters.ip.trim()
  if (filters.deviceId) params.deviceId = filters.deviceId.trim()
  const res = await listGames(params)
  if (res.code === 200) { list.value = res.data.list; total.value = res.data.total }
  loading.value = false
}

async function openDetail(row) {
  const res = await getGame(row.gameId)
  if (res.code === 200) { detail.value = res.data; detailVisible.value = true }
  else ElMessage.error(res.msg)
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除游戏「${row.nickname||row.gameId}」？此操作不可恢复`, '提示', { type:'warning' })
  const res = await deleteGame(row.gameId)
  if (res.code === 200) { ElMessage.success('删除成功'); loadList() } else ElMessage.error(res.msg)
}
</script>

<style scoped>
.pane-wrap {}
.filter-bar { display:flex; gap:10px; margin-bottom:16px; flex-wrap:wrap; align-items:center; }
.filter-btn { border-radius:8px; font-weight:600; }
.filter-stat { margin-left:auto; font-size:13px; color:#94a3b8; }
.data-table { border-radius:10px; overflow:hidden; }
.data-table :deep(th.el-table__cell) { background:#f8fafc; color:#475569; font-weight:600; font-size:12px; border-bottom:1px solid #e2e8f0; }
.data-table :deep(td.el-table__cell) { font-size:13px; color:#334155; }
.data-table :deep(.el-table__row:hover > td) { background:#f5f3ff !important; }
.world-dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:4px; vertical-align:middle; }
.world-dot.modern { background:#3b82f6; }
.world-dot.xianxia { background:#f59e0b; }
.world-dot.bazi { background:#8b5cf6; }
.mono-text { font-family:'SF Mono',SFMono-Regular,Consolas,'Liberation Mono',Menlo,monospace; font-size:12px; color:#64748b; }
.nickname-text { font-weight:600; color:#1e293b; }
.age-text { font-weight:600; }
.status-badge { display:inline-block; padding:2px 10px; border-radius:10px; font-size:12px; font-weight:500; }
.status-badge.ongoing { background:#ecfdf5; color:#059669; }
.status-badge.finished { background:#f1f5f9; color:#64748b; }
.score-text { font-weight:700; font-size:14px; }
.score-text.high { color:#059669; }
.score-text.mid { color:#d97706; }
.score-text.low { color:#94a3b8; }
.title-name { color:#6366f1; font-weight:500; }
.time-text { font-size:12px; color:#94a3b8; }
.pager-bar { display:flex; justify-content:flex-end; margin-top:14px; }

.detail-dialog :deep(.el-dialog__header) { border-bottom:1px solid #f1f5f9; padding-bottom:14px; margin-bottom:0; }
.detail-dialog :deep(.el-dialog__body) { padding:20px; max-height:70vh; overflow-y:auto; }
.detail-header { display:flex; align-items:center; gap:16px; margin-bottom:20px; padding:16px; background:#f8fafc; border-radius:12px; }
.detail-avatar { width:48px; height:48px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:18px; font-weight:700; background:#e0e7ff; color:#4338ca; }
.detail-identity { flex:1; }
.detail-nickname { font-size:18px; font-weight:700; color:#1e293b; margin-bottom:4px; }
.detail-meta { font-size:13px; color:#64748b; display:flex; align-items:center; gap:4px; }
.meta-sep { color:#cbd5e1; }
.detail-score { text-align:center; }
.score-circle { width:56px; height:56px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:20px; font-weight:800; }
.score-circle.high { background:#ecfdf5; color:#059669; }
.score-circle.mid { background:#fffbeb; color:#d97706; }
.score-circle.low { background:#f1f5f9; color:#94a3b8; }
.score-label { font-size:12px; color:#94a3b8; margin-top:4px; }
.detail-desc :deep(.el-descriptions__label) { width:80px; font-weight:600; color:#475569; }
.json-block { margin:0; font-size:12px; color:#475569; background:#f8fafc; padding:8px; border-radius:6px; font-family:'SF Mono',SFMono-Regular,Consolas,monospace; max-height:160px; overflow:auto; }
.attr-grid { display:flex; flex-wrap:wrap; gap:8px 16px; }
.attr-item { display:flex; align-items:center; gap:4px; }
.attr-label { font-size:13px; color:#64748b; }
.attr-val { font-size:14px; font-weight:700; color:#334155; }
.attr-val.pos { color:#059669; }
.attr-val.neg { color:#dc2626; }
.life-state-section { display:flex; flex-direction:column; gap:6px; }
.state-tags { display:flex; flex-wrap:wrap; align-items:center; gap:4px; }
.state-label { font-size:13px; color:#64748b; font-weight:600; min-width:70px; }
.other-state-item { font-size:12px; color:#64748b; background:#f8fafc; padding:2px 8px; border-radius:4px; margin-right:8px; }
.timeline-section { margin-top:20px; }
.timeline-title { font-size:15px; font-weight:700; color:#1e293b; margin-bottom:14px; padding-left:2px; }
.detail-timeline { padding-left:4px; }
.tl-event { font-size:13px; color:#334155; line-height:1.5; }
.tl-changes { display:flex; flex-wrap:wrap; gap:4px; margin-top:4px; }
.change-tag { display:inline-block; padding:1px 8px; border-radius:6px; font-size:11px; font-weight:600; }
.change-tag.up { background:#ecfdf5; color:#059669; }
.change-tag.down { background:#fef2f2; color:#dc2626; }
</style>
