<template>
  <div>
    <div style="display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap">
      <el-select v-model="filters.world" placeholder="世界" clearable style="width:120px" @change="loadList">
        <el-option label="现代都市" value="modern" /><el-option label="凡人修仙" value="xianxia" /><el-option label="八字世界" value="bazi" />
      </el-select>
      <el-input v-model="filters.category" placeholder="类别" clearable style="width:140px" @clear="loadList" />
      <el-button type="primary" @click="loadList">查询</el-button>
      <el-button @click="openCreate">新增事件</el-button>
    </div>
    <el-table :data="list" border stripe size="small" v-loading="loading">
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="world" label="世界" width="90" />
      <el-table-column prop="title" label="标题" min-width="160" show-overflow-tooltip />
      <el-table-column prop="category" label="类别" width="100" />
      <el-table-column label="年龄" width="100">
        <template #default="{row}">{{ row.age_min }}-{{ row.age_max }}</template>
      </el-table-column>
      <el-table-column prop="rarity" label="稀有度" width="80" />
      <el-table-column prop="choices_count" label="选项数" width="70" />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{row}">
          <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <div style="display:flex;justify-content:right;margin-top:12px">
      <el-pagination small background layout="prev,pager,next,total" :total="total" :page-size="pageSize" v-model:current-page="page" @current-change="loadList" />
    </div>

    <el-dialog v-model="dialogVisible" :title="isEdit?'编辑事件':'新增事件'" width="680px" destroy-on-close>
      <el-form :model="form" label-width="90px" size="small">
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="世界"><el-select v-model="form.world"><el-option label="现代都市" value="modern" /><el-option label="凡人修仙" value="xianxia" /><el-option label="八字世界" value="bazi" /></el-select></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="类别"><el-input v-model="form.category" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="标题"><el-input v-model="form.title" /></el-form-item>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="3" /></el-form-item>
        <el-row :gutter="16">
          <el-col :span="8"><el-form-item label="最小年龄"><el-input-number v-model="form.age_min" :min="0" :max="100" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="最大年龄"><el-input-number v-model="form.age_max" :min="0" :max="100" /></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="稀有度"><el-select v-model="form.rarity"><el-option label="common" value="common" /><el-option label="rare" value="rare" /><el-option label="epic" value="epic" /></el-select></el-form-item></el-col>
        </el-row>
        <el-form-item label="选项"><el-input v-model="choicesJson" type="textarea" :rows="4" placeholder='[{"id":"a","text":"选项A"}]' /></el-form-item>
        <el-form-item label="属性变化"><el-input v-model="attrChangesJson" type="textarea" :rows="3" placeholder='[{"health":1}]' /></el-form-item>
        <el-form-item label="标签"><el-input v-model="tagsStr" placeholder="逗号分隔" /></el-form-item>
        <el-form-item label="前置条件"><el-input v-model="requiresStr" placeholder="逗号分隔" /></el-form-item>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="时代"><el-input v-model="form.era" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="触发权重"><el-input-number v-model="form.trigger_weight" :min="1" /></el-form-item></el-col>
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
const filters = reactive({ world: '', category: '' })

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

async function loadList() {
  loading.value = true
  const params = { page: page.value, pageSize }
  if (filters.world) params.world = filters.world
  if (filters.category) params.category = filters.category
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
