<template>
  <div class="pane-wrap">
    <div class="filter-bar">
      <el-select v-model="filters.world" placeholder="世界" clearable style="width:110px" @change="loadList">
        <el-option label="现代都市" value="modern" /><el-option label="凡人修仙" value="xianxia" /><el-option label="八字世界" value="bazi" />
      </el-select>
      <el-input v-model="filters.title" placeholder="搜索标题" clearable style="width:160px" @clear="loadList" prefix-icon="🔍" />
      <el-input v-model="filters.category" placeholder="搜索类别" clearable style="width:140px" @clear="loadList" prefix-icon="🔍" />
      <el-input-number v-model="filters.ageMin" placeholder="最小年龄" :min="0" :max="100" controls-position="right" style="width:100px" />
      <span class="age-sep">-</span>
      <el-input-number v-model="filters.ageMax" placeholder="最大年龄" :min="0" :max="100" controls-position="right" style="width:100px" />
      <el-button type="primary" @click="loadList" class="filter-btn">查询</el-button>
      <el-button @click="openCreate" class="filter-btn-create">+ 新增事件</el-button>
    </div>
    <el-table :data="list" size="small" v-loading="loading" class="data-table">
      <el-table-column prop="id" label="ID" width="60" align="center" />
      <el-table-column prop="world" label="世界" width="90" align="center">
        <template #default="{row}">
          <span :class="['world-dot', row.world]"></span>
          {{ worldLabel(row.world) }}
        </template>
      </el-table-column>
      <el-table-column prop="title" label="标题" min-width="160" show-overflow-tooltip />
      <el-table-column prop="category" label="类别" width="100" align="center">
        <template #default="{row}"><el-tag size="small" effect="plain" round>{{ row.category }}</el-tag></template>
      </el-table-column>
      <el-table-column label="年龄" width="100" align="center">
        <template #default="{row}">{{ row.age_min }}-{{ row.age_max }}</template>
      </el-table-column>
      <el-table-column prop="rarity" label="稀有度" width="80" align="center">
        <template #default="{row}"><el-tag :type="rarityType(row.rarity)" size="small" effect="dark" round>{{ row.rarity }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="choices_count" label="选项" width="60" align="center" />
      <el-table-column label="操作" width="120" fixed="right" align="center">
        <template #default="{row}">
          <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <div class="pager-bar">
      <el-pagination small background layout="prev,pager,next,total" :total="total" :page-size="pageSize" v-model:current-page="page" @current-change="loadList" />
    </div>

    <el-dialog v-model="dialogVisible" :title="isEdit?'编辑事件':'新增事件'" width="680px" destroy-on-close class="edit-dialog">
      <el-form :model="form" label-width="90px" size="default">
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="世界"><el-select v-model="form.world" style="width:100%"><el-option label="现代都市" value="modern" /><el-option label="凡人修仙" value="xianxia" /><el-option label="八字世界" value="bazi" /></el-select></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="类别"><el-input v-model="form.category" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="标题"><el-input v-model="form.title" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="3" /></el-form-item>
        <el-row :gutter="16">
          <el-col :span="8"><el-form-item label="最小年龄"><el-input-number v-model="form.age_min" :min="0" :max="100" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="最大年龄"><el-input-number v-model="form.age_max" :min="0" :max="100" style="width:100%" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="稀有度"><el-select v-model="form.rarity" style="width:100%"><el-option label="common" value="common" /><el-option label="rare" value="rare" /><el-option label="epic" value="epic" /></el-select></el-form-item></el-col>
        </el-row>
        <el-form-item label="选项"><el-input v-model="choicesJson" type="textarea" :rows="4" placeholder='[{"id":"a","text":"选项A"}]' /></el-form-item>
        <el-form-item label="属性变化"><el-input v-model="attrChangesJson" type="textarea" :rows="3" placeholder='[{"health":1}]' /></el-form-item>
        <el-form-item label="标签"><el-input v-model="tagsStr" placeholder="逗号分隔" /></el-form-item>
        <el-form-item label="前置条件"><el-input v-model="requiresStr" placeholder="逗号分隔" /></el-form-item>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="时代"><el-input v-model="form.era" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="触发权重"><el-input-number v-model="form.trigger_weight" :min="1" style="width:100%" /></el-form-item></el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible=false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { listEvents, getEvent, createEvent, updateEvent, deleteEvent } from '../../api/admin'
import { ElMessage, ElMessageBox } from 'element-plus'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const filters = reactive({ world: '', category: '', title: '', ageMin: undefined, ageMax: undefined })

const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const submitting = ref(false)
const form = reactive({ world:'modern', title:'', description:'', category:'general', age_min:0, age_max:100, rarity:'common', era:'era:2020s', trigger_weight:100 })
const choicesJson = ref('[]')
const attrChangesJson = ref('')
const tagsStr = ref('')
const requiresStr = ref('')

onMounted(loadList)

function worldLabel(w) { return { modern:'现代', xianxia:'修仙', bazi:'八字' }[w] || w }
function rarityType(r) { return { common:'info', rare:'warning', epic:'danger' }[r] || 'info' }

async function loadList() {
  loading.value = true
  const params = { page: page.value, pageSize }
  if (filters.world) params.world = filters.world
  if (filters.category) params.category = filters.category
  if (filters.title) params.title = filters.title.trim()
  if (filters.ageMin !== undefined && filters.ageMin !== null) params.ageMin = filters.ageMin
  if (filters.ageMax !== undefined && filters.ageMax !== null) params.ageMax = filters.ageMax
  const res = await listEvents(params)
  if (res.code === 200) { list.value = res.data.list; total.value = res.data.total }
  loading.value = false
}

function resetForm() {
  Object.assign(form, { world:'modern', title:'', description:'', category:'general', age_min:0, age_max:100, rarity:'common', era:'era:2020s', trigger_weight:100 })
  choicesJson.value = '[]'; attrChangesJson.value = ''; tagsStr.value = ''; requiresStr.value = ''
}

function openCreate() { resetForm(); isEdit.value = false; dialogVisible.value = true }

async function openEdit(row) {
  const res = await getEvent(row.id)
  if (res.code !== 200) return ElMessage.error(res.msg)
  const d = res.data
  Object.assign(form, { world:d.world, title:d.title, description:d.description, category:d.category, age_min:d.age_min, age_max:d.age_max, rarity:d.rarity, era:d.era, trigger_weight:d.trigger_weight })
  choicesJson.value = JSON.stringify(d.choices || [], null, 2)
  attrChangesJson.value = d.attr_changes ? JSON.stringify(d.attr_changes, null, 2) : ''
  tagsStr.value = (d.tags || []).join(',')
  requiresStr.value = (d.requires || []).join(',')
  editId.value = d.id; isEdit.value = true; dialogVisible.value = true
}

async function handleSubmit() {
  submitting.value = true
  try {
    const payload = { ...form }
    try { payload.choices = JSON.parse(choicesJson.value) } catch { payload.choices = [] }
    try { payload.attr_changes = attrChangesJson.value ? JSON.parse(attrChangesJson.value) : null } catch { payload.attr_changes = null }
    payload.tags = tagsStr.value ? tagsStr.value.split(',').map(s => s.trim()).filter(Boolean) : []
    payload.requires = requiresStr.value ? requiresStr.value.split(',').map(s => s.trim()).filter(Boolean) : []
    const res = isEdit.value ? await updateEvent(editId.value, payload) : await createEvent(payload)
    if (res.code === 200) { ElMessage.success(isEdit.value ? '更新成功' : '创建成功'); dialogVisible.value = false; loadList() }
    else ElMessage.error(res.msg || '操作失败')
  } catch(e) { ElMessage.error('请求失败') }
  finally { submitting.value = false }
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除事件「${row.title}」？`, '提示', { type:'warning' })
  const res = await deleteEvent(row.id)
  if (res.code === 200) { ElMessage.success('删除成功'); loadList() } else ElMessage.error(res.msg)
}
</script>

<style scoped>
.pane-wrap {}
.filter-bar { display:flex; gap:10px; margin-bottom:16px; flex-wrap:wrap; align-items:center; }
.age-sep { color:#94a3b8; font-size:14px; }
.filter-btn { border-radius:8px; font-weight:600; }
.filter-btn-create { border-radius:8px; font-weight:600; border:1px dashed #6366f1; color:#6366f1; background:transparent; }
.filter-btn-create:hover { background:#f5f3ff; border-color:#4f46e5; color:#4f46e5; }
.data-table { border-radius:10px; overflow:hidden; }
.data-table :deep(th.el-table__cell) { background:#f8fafc; color:#475569; font-weight:600; font-size:12px; border-bottom:1px solid #e2e8f0; }
.data-table :deep(td.el-table__cell) { font-size:13px; color:#334155; }
.data-table :deep(.el-table__row:hover > td) { background:#f5f3ff !important; }
.world-dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:4px; vertical-align:middle; }
.world-dot.modern { background:#3b82f6; }
.world-dot.xianxia { background:#f59e0b; }
.world-dot.bazi { background:#8b5cf6; }
.pager-bar { display:flex; justify-content:flex-end; margin-top:14px; }
.edit-dialog :deep(.el-dialog__header) { border-bottom:1px solid #f1f5f9; padding-bottom:14px; margin-bottom:0; }
.edit-dialog :deep(.el-dialog__footer) { border-top:1px solid #f1f5f9; padding-top:14px; }
</style>
