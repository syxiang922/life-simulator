<template>
  <div class="pane-wrap">
    <div class="filter-bar">
      <el-select v-model="filters.world" placeholder="世界" clearable style="width:130px" @change="loadList">
        <el-option label="现代都市" value="modern" /><el-option label="凡人修仙" value="xianxia" /><el-option label="八字世界" value="bazi" />
      </el-select>
      <el-button type="primary" @click="loadList" class="filter-btn">查询</el-button>
      <el-button @click="openCreate" class="filter-btn-create">+ 新增天赋</el-button>
    </div>
    <el-table :data="list" size="small" v-loading="loading" class="data-table">
      <el-table-column prop="id" label="ID" width="60" align="center" />
      <el-table-column prop="talent_id" label="天赋ID" width="140" show-overflow-tooltip />
      <el-table-column prop="world" label="世界" width="90" align="center">
        <template #default="{row}">
          <span :class="['world-dot', row.world]"></span>
          {{ worldLabel(row.world) }}
        </template>
      </el-table-column>
      <el-table-column prop="name" label="名称" width="120">
        <template #default="{row}"><span class="talent-name">{{ row.name }}</span></template>
      </el-table-column>
      <el-table-column prop="grade" label="品级" width="70" align="center">
        <template #default="{row}"><el-tag :type="gradeType(row.grade)" size="small" effect="dark" round>{{ row.grade }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="age_group" label="年龄段" width="80" align="center" />
      <el-table-column prop="polarity" label="极性" width="80" align="center">
        <template #default="{row}">
          <span :class="['polarity-badge', row.polarity]">{{ row.polarity === 'positive' ? '正面' : '负面' }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="rarity" label="权重" width="70" align="center" />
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

    <el-dialog v-model="dialogVisible" :title="isEdit?'编辑天赋':'新增天赋'" width="600px" destroy-on-close class="edit-dialog">
      <el-form :model="form" label-width="90px" size="default">
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="世界"><el-select v-model="form.world" style="width:100%"><el-option label="现代都市" value="modern" /><el-option label="凡人修仙" value="xianxia" /><el-option label="八字世界" value="bazi" /></el-select></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="天赋ID"><el-input v-model="form.talent_id" :disabled="isEdit" /></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="名称"><el-input v-model="form.name" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="品级"><el-select v-model="form.grade" style="width:100%"><el-option v-for="g in ['SS','S','A','B','C','D']" :key="g" :label="g" :value="g" /></el-select></el-form-item></el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="8"><el-form-item label="年龄段"><el-select v-model="form.age_group" style="width:100%"><el-option v-for="a in ['0-6','6-10','10-18','18-30','30-50','50+']" :key="a" :label="a" :value="a" /></el-select></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="极性"><el-select v-model="form.polarity" style="width:100%"><el-option label="正面" value="positive" /><el-option label="负面" value="negative" /></el-select></el-form-item></el-col>
          <el-col :span="8"><el-form-item label="权重"><el-input-number v-model="form.rarity" :min="0.01" :max="1" :step="0.01" :precision="2" style="width:100%" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="描述"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
        <el-form-item label="效果"><el-input v-model="effectJson" type="textarea" :rows="3" placeholder='{"stats_mod":{"intelligence":1},"tags_add":["genius"]}' /></el-form-item>
        <el-row :gutter="16">
          <el-col :span="12"><el-form-item label="槽位权重"><el-input-number v-model="form.slot_weight" :min="0.5" :max="5" :step="0.5" style="width:100%" /></el-form-item></el-col>
          <el-col :span="12"><el-form-item label="高级天赋"><el-switch v-model="form.is_premium" /></el-form-item></el-col>
        </el-row>
        <el-form-item label="衰减配置"><el-input v-model="decayJson" placeholder='{"half_age":40,"null_age":60}' /></el-form-item>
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
import { listTalents, getTalent, createTalent, updateTalent, deleteTalent } from '../../api/admin'
import { ElMessage, ElMessageBox } from 'element-plus'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const filters = reactive({ world: '' })

const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const submitting = ref(false)
const form = reactive({ talent_id:'', world:'modern', name:'', grade:'C', age_group:'0-6', polarity:'positive', description:'', rarity:0.1, slot_weight:1.0, is_premium:false })
const effectJson = ref('{}')
const decayJson = ref('')

onMounted(loadList)

function worldLabel(w) { return { modern:'现代', xianxia:'修仙', bazi:'八字' }[w] || w }
function gradeType(g) { return { SS:'danger', S:'danger', A:'warning', B:'', C:'info', D:'info' }[g] || 'info' }

async function loadList() {
  loading.value = true
  const params = { page: page.value, pageSize }
  if (filters.world) params.world = filters.world
  const res = await listTalents(params)
  if (res.code === 200) { list.value = res.data.list; total.value = res.data.total }
  loading.value = false
}

function resetForm() {
  Object.assign(form, { talent_id:'', world:'modern', name:'', grade:'C', age_group:'0-6', polarity:'positive', description:'', rarity:0.1, slot_weight:1.0, is_premium:false })
  effectJson.value = '{}'; decayJson.value = ''
}

function openCreate() { resetForm(); isEdit.value = false; dialogVisible.value = true }

async function openEdit(row) {
  const res = await getTalent(row.id)
  if (res.code !== 200) return ElMessage.error(res.msg)
  const d = res.data
  Object.assign(form, { talent_id:d.talent_id, world:d.world, name:d.name, grade:d.grade, age_group:d.age_group, polarity:d.polarity, description:d.description||'', rarity:d.rarity, slot_weight:d.slot_weight||1, is_premium:d.is_premium||false })
  effectJson.value = d.effect ? JSON.stringify(d.effect, null, 2) : '{}'
  decayJson.value = d.decay_config ? JSON.stringify(d.decay_config) : ''
  editId.value = d.id; isEdit.value = true; dialogVisible.value = true
}

async function handleSubmit() {
  submitting.value = true
  try {
    const payload = { ...form }
    try { payload.effect = JSON.parse(effectJson.value) } catch { payload.effect = {} }
    try { payload.decay_config = decayJson.value ? JSON.parse(decayJson.value) : null } catch { payload.decay_config = null }
    const res = isEdit.value ? await updateTalent(editId.value, payload) : await createTalent(payload)
    if (res.code === 200) { ElMessage.success(isEdit.value ? '更新成功' : '创建成功'); dialogVisible.value = false; loadList() }
    else ElMessage.error(res.msg || '操作失败')
  } catch(e) { ElMessage.error('请求失败') }
  finally { submitting.value = false }
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除天赋「${row.name}」？`, '提示', { type:'warning' })
  const res = await deleteTalent(row.id)
  if (res.code === 200) { ElMessage.success('删除成功'); loadList() } else ElMessage.error(res.msg)
}
</script>

<style scoped>
.pane-wrap {}
.filter-bar { display:flex; gap:10px; margin-bottom:16px; flex-wrap:wrap; align-items:center; }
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
.talent-name { font-weight:600; color:#1e293b; }
.polarity-badge { display:inline-block; padding:2px 10px; border-radius:10px; font-size:12px; font-weight:500; }
.polarity-badge.positive { background:#ecfdf5; color:#059669; }
.polarity-badge.negative { background:#fef2f2; color:#dc2626; }
.pager-bar { display:flex; justify-content:flex-end; margin-top:14px; }
.edit-dialog :deep(.el-dialog__header) { border-bottom:1px solid #f1f5f9; padding-bottom:14px; margin-bottom:0; }
.edit-dialog :deep(.el-dialog__footer) { border-top:1px solid #f1f5f9; padding-top:14px; }
</style>
