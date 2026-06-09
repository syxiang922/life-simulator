<template>
  <div v-if="!loggedIn" class="login-page">
    <div class="login-bg"></div>
    <div class="login-card">
      <div class="login-icon">🎮</div>
      <h2 class="login-title">人生模拟器</h2>
      <p class="login-subtitle">后台管理系统</p>
      <el-form @submit.prevent="handleToken">
        <el-form-item>
          <el-input v-model="tokenInput" placeholder="请输入管理 Token" show-password size="large" prefix-icon="🔑" />
        </el-form-item>
        <el-button type="primary" size="large" style="width:100%;font-weight:600;letter-spacing:1px" @click="handleToken">进入后台</el-button>
      </el-form>
    </div>
  </div>
  <div v-else class="admin-page">
    <header class="admin-header">
      <div class="header-left">
        <span class="header-icon">🎮</span>
        <span class="header-title">人生模拟器 · 后台管理</span>
      </div>
      <el-button text @click="logout" class="header-logout">
        <span>退出</span>
      </el-button>
    </header>
    <main class="admin-main">
      <el-tabs v-model="activeTab" class="admin-tabs">
        <el-tab-pane label="事件管理" name="events"><EventsPane /></el-tab-pane>
        <el-tab-pane label="天赋管理" name="talents"><TalentsPane /></el-tab-pane>
        <el-tab-pane label="游戏数据" name="games"><GamesPane /></el-tab-pane>
        <el-tab-pane label="AI配置" name="ai"><AIConfigPane /></el-tab-pane>
        <el-tab-pane label="标签翻译" name="tags"><TagsPane /></el-tab-pane>
      </el-tabs>
    </main>
  </div>
</template>

<script setup>
import { ref, watch, onMounted } from 'vue'
import { adminCheck } from '../api/admin'
import { ElMessage } from 'element-plus'
import EventsPane from './admin/EventsPane.vue'
import TalentsPane from './admin/TalentsPane.vue'
import GamesPane from './admin/GamesPane.vue'
import AIConfigPane from './admin/AIConfigPane.vue'
import TagsPane from './admin/TagsPane.vue'

const loggedIn = ref(false)
const tokenInput = ref('')
const activeTab = ref(localStorage.getItem('admin_tab') || 'events')

watch(activeTab, (v) => localStorage.setItem('admin_tab', v))

onMounted(async () => {
  const params = new URLSearchParams(location.search)
  const urlToken = params.get('token')
  const saved = localStorage.getItem('admin_token')
  const token = urlToken || saved
  if (token) {
    localStorage.setItem('admin_token', token)
    try {
      const res = await adminCheck()
      if (res.code === 200) loggedIn.value = true
      else { localStorage.removeItem('admin_token'); ElMessage.error('Token 无效') }
    } catch { localStorage.removeItem('admin_token') }
  }
})

async function handleToken() {
  if (!tokenInput.value.trim()) return ElMessage.warning('请输入 Token')
  localStorage.setItem('admin_token', tokenInput.value.trim())
  try {
    const res = await adminCheck()
    if (res.code === 200) { loggedIn.value = true; ElMessage.success('验证成功') }
    else { localStorage.removeItem('admin_token'); ElMessage.error('Token 无效') }
  } catch { localStorage.removeItem('admin_token'); ElMessage.error('验证失败') }
}

function logout() {
  localStorage.removeItem('admin_token')
  loggedIn.value = false
}
</script>

<style scoped>
.login-page { min-height:100vh; display:flex; justify-content:center; align-items:center; background:#0f172a; position:relative; overflow:hidden; }
.login-bg { position:absolute; inset:0; background:radial-gradient(ellipse at 30% 20%, rgba(99,102,241,0.15) 0%, transparent 50%), radial-gradient(ellipse at 70% 80%, rgba(168,85,247,0.1) 0%, transparent 50%); }
.login-card { position:relative; z-index:1; width:400px; padding:48px 36px 36px; background:rgba(30,41,59,0.8); border:1px solid rgba(99,102,241,0.2); border-radius:20px; backdrop-filter:blur(20px); }
.login-icon { text-align:center; font-size:48px; margin-bottom:12px; }
.login-title { text-align:center; font-size:24px; font-weight:800; color:#e2e8f0; margin:0 0 4px; letter-spacing:1px; }
.login-subtitle { text-align:center; font-size:14px; color:#64748b; margin:0 0 32px; }
.login-card :deep(.el-input__wrapper) { background:rgba(15,23,42,0.6); border:1px solid rgba(99,102,241,0.2); border-radius:10px; box-shadow:none; }
.login-card :deep(.el-input__wrapper:hover) { border-color:rgba(99,102,241,0.4); }
.login-card :deep(.el-input__inner) { color:#e2e8f0; }
.login-card :deep(.el-input__inner::placeholder) { color:#475569; }
.login-card :deep(.el-button--primary) { background:linear-gradient(135deg,#6366f1,#4f46e5); border:none; border-radius:10px; height:44px; }

.admin-page { min-height:100vh; background:#f1f5f9; display:flex; flex-direction:column; }
.admin-header { height:56px; background:#fff; border-bottom:1px solid #e2e8f0; display:flex; align-items:center; justify-content:space-between; padding:0 24px; flex-shrink:0; box-shadow:0 1px 3px rgba(0,0,0,0.04); }
.header-left { display:flex; align-items:center; gap:10px; }
.header-icon { font-size:22px; }
.header-title { font-size:16px; font-weight:700; color:#1e293b; letter-spacing:0.5px; }
.header-logout { color:#64748b; font-size:14px; }
.admin-main { flex:1; padding:20px 24px; max-width:1400px; width:100%; margin:0 auto; box-sizing:border-box; }
.admin-tabs { background:#fff; border-radius:12px; padding:4px 20px 20px; box-shadow:0 1px 3px rgba(0,0,0,0.04); border:1px solid #e2e8f0; }
.admin-tabs :deep(.el-tabs__header) { margin-bottom:16px; }
.admin-tabs :deep(.el-tabs__nav-wrap::after) { height:1px; background:#f1f5f9; }
.admin-tabs :deep(.el-tabs__active-bar) { height:3px; border-radius:2px; }
.admin-tabs :deep(.el-tabs__item) { font-size:14px; font-weight:600; color:#64748b; padding:0 20px; height:44px; line-height:44px; }
.admin-tabs :deep(.el-tabs__item.is-active) { color:#4f46e5; }
.admin-tabs :deep(.el-tabs__content) { max-height:calc(100vh - 160px); overflow-y:auto; }
</style>
