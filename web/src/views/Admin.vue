<template>
  <div v-if="!loggedIn" class="login-wrap">
    <el-card class="login-card">
      <h2 style="text-align:center;margin-bottom:20px">人生模拟器 - 后台管理</h2>
      <el-form @submit.prevent="handleToken">
        <el-form-item label="管理 Token">
          <el-input v-model="tokenInput" placeholder="请输入管理 Token" show-password />
        </el-form-item>
        <el-button type="primary" style="width:100%" @click="handleToken">进入后台</el-button>
      </el-form>
    </el-card>
  </div>
  <div v-else class="admin-wrap">
    <div class="admin-header">
      <h3>人生模拟器 - 后台管理</h3>
      <el-button text @click="logout">退出</el-button>
    </div>
    <el-tabs v-model="activeTab" class="admin-tabs">
      <el-tab-pane label="事件管理" name="events"><EventsPane /></el-tab-pane>
      <el-tab-pane label="天赋管理" name="talents"><TalentsPane /></el-tab-pane>
      <el-tab-pane label="游戏数据" name="games"><GamesPane /></el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { adminCheck } from '../api/admin'
import { ElMessage } from 'element-plus'
import EventsPane from './admin/EventsPane.vue'
import TalentsPane from './admin/TalentsPane.vue'
import GamesPane from './admin/GamesPane.vue'

const loggedIn = ref(false)
const tokenInput = ref('')
const activeTab = ref('events')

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
.login-wrap { display:flex; justify-content:center; align-items:center; min-height:100vh; background:#f0f2f5; }
.login-card { width:380px; }
.admin-wrap { padding:16px 24px; max-width:1400px; margin:0 auto; }
.admin-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; }
.admin-tabs :deep(.el-tabs__content) { max-height:calc(100vh - 140px); overflow-y:auto; }
</style>
