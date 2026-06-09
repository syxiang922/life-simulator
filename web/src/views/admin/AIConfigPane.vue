<template>
  <div class="pane-wrap">
    <div class="filter-bar">
      <span class="config-title">AI 模型配置</span>
      <el-button type="primary" @click="loadConfig" :loading="loading">刷新</el-button>
      <el-button type="success" @click="saveConfig" :loading="saving">保存配置</el-button>
    </div>
    <el-form :model="form" label-width="120px" size="default" class="config-form" v-loading="loading">
      <el-form-item label="API 端点">
        <el-input v-model="form.endpoint" placeholder="https://api.deepseek.com/v1/chat/completions" />
      </el-form-item>
      <el-form-item label="API Key">
        <el-input v-model="form.api_key" :type="showKey ? 'text' : 'password'" placeholder="sk-..." show-password />
        <el-button link @click="toggleShowKey" style="margin-left:4px">{{ showKey ? '隐藏' : '显示' }}</el-button>
      </el-form-item>
      <el-form-item label="模型名称">
        <el-input v-model="form.model" placeholder="deepseek-chat" />
      </el-form-item>
      <el-row :gutter="16">
        <el-col :span="12">
          <el-form-item label="温度">
            <el-input-number v-model="form.temperature" :min="0" :max="2" :step="0.1" :precision="1" style="width:100%" />
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="最大Token">
            <el-input-number v-model="form.max_tokens" :min="100" :max="1000000" :step="1000" style="width:100%" />
          </el-form-item>
        </el-col>
      </el-row>
      <el-form-item label="深度思考">
        <el-switch v-model="form.enable_thinking" active-text="开启" inactive-text="关闭" />
      </el-form-item>
    </el-form>
    <el-alert title="提示" type="info" :closable="false" style="margin-top:20px">
      支持 OpenAI 兼容接口，如 DeepSeek、MiniMax、OpenAI 等。保存后立即生效。
    </el-alert>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { getAIConfig, updateAIConfig } from '../../api/admin'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const saving = ref(false)
const showKey = ref(false)
const fullKey = ref('')
const form = reactive({
  endpoint: 'https://api.deepseek.com/v1/chat/completions',
  api_key: '',
  model: 'deepseek-chat',
  temperature: 0.9,
  max_tokens: 1000000,
  enable_thinking: false,
})

onMounted(loadConfig)

async function loadConfig() {
  loading.value = true
  try {
    const res = await getAIConfig()
    if (res.code === 200 && res.data) {
      Object.assign(form, res.data)
      fullKey.value = res.data.api_key_full || res.data.api_key
    }
  } catch (e) {}
  loading.value = false
}

function toggleShowKey() {
  showKey.value = !showKey.value
  form.api_key = showKey.value ? fullKey.value : (fullKey.value ? fullKey.value.slice(0, 8) + '***' + fullKey.value.slice(-4) : '')
}

async function saveConfig() {
  saving.value = true
  try {
    const payload = { ...form }
    if (!showKey.value && fullKey.value) payload.api_key = fullKey.value
    const res = await updateAIConfig(payload)
    if (res.code === 200) { ElMessage.success('保存成功') }
    else ElMessage.error(res.msg || '保存失败')
  } catch (e) { ElMessage.error('保存失败') }
  saving.value = false
}
</script>

<style scoped>
.pane-wrap {}
.filter-bar { display:flex; gap:10px; margin-bottom:16px; align-items:center; }
.config-title { font-size:16px; font-weight:700; color:#1e293b; margin-right:auto; }
.config-form { max-width:600px; }
.config-form :deep(.el-form-item__label) { font-weight:600; color:#475569; }
</style>
