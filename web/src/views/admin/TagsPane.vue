<template>
  <div class="pane-wrap">
    <div class="filter-bar">
      <el-select v-model="filters.category" placeholder="分类" clearable style="width:120px" @change="loadList">
        <el-option label="状态" value="status" /><el-option label="属性" value="attr" /><el-option label="关系" value="relation" /><el-option label="其他" value="other" />
      </el-select>
      <el-input v-model="filters.keyword" placeholder="搜索标签或翻译" clearable style="width:200px" @clear="loadList" prefix-icon="🔍" />
      <el-button type="primary" @click="loadList" class="filter-btn">查询</el-button>
      <el-button @click="openAdd" class="filter-btn">新增</el-button>
      <div class="filter-stat">共 {{ total }} 条</div>
    </div>
    <el-table :data="list" size="small" v-loading="loading" class="data-table">
      <el-table-column prop="id" label="ID" width="60" align="center" />
      <el-table-column prop="tagKey" label="标签Key" min-width="180" show-overflow-tooltip>
        <template #default="{row}"><span class="mono-text">{{ row.tagKey }}</span></template>
      </el-table-column>
      <el-table-column prop="zhLabel" label="中文翻译" min-width="150">
        <template #default="{row}"><span style="font-weight:600">{{ row.zhLabel }}</span></template>
      </el-table-column>
      <el-table-column prop="category" label="分类" width="100" align="center">
        <template #default="{row}">{{ categoryLabel(row.category) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right" align="center">
        <template #default="{row}">
          <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="formVisible" :title="isEdit ? '编辑标签' : '新增标签'" width="440px" destroy-on-close>
      <el-form :model="form" label-width="80px" size="default">
        <el-form-item label="标签Key">
          <el-input v-model="form.tagKey" :disabled="isEdit" placeholder="如 sick, married" />
        </el-form-item>
        <el-form-item label="中文翻译">
          <el-input v-model="form.zhLabel" placeholder="如 生病、已婚" />
        </el-form-item>
        <el-form-item label="分类">
          <el-select v-model="form.category" style="width:100%">
            <el-option label="状态" value="status" /><el-option label="属性" value="attr" /><el-option label="关系" value="relation" /><el-option label="其他" value="other" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { listTags, createTag, updateTag, deleteTag } from '../../api/admin'
import { ElMessage, ElMessageBox } from 'element-plus'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const filters = reactive({ category: '', keyword: '' })
const formVisible = ref(false)
const isEdit = ref(false)
const form = reactive({ id: null, tagKey: '', zhLabel: '', category: 'status' })

onMounted(loadList)

function categoryLabel(c) { return { status: '状态', attr: '属性', relation: '关系', other: '其他' }[c] || c || '其他' }

async function loadList() {
  loading.value = true
  const params = {}
  if (filters.category) params.category = filters.category
  const res = await listTags(params)
  if (res.code === 200) {
    let rows = res.data || []
    if (filters.keyword) {
      const kw = filters.keyword.toLowerCase()
      rows = rows.filter(r => r.tagKey.toLowerCase().includes(kw) || r.zhLabel.includes(kw))
    }
    list.value = rows
    total.value = rows.length
  }
  loading.value = false
}

function openAdd() { isEdit.value = false; Object.assign(form, { id: null, tagKey: '', zhLabel: '', category: 'status' }); formVisible.value = true }
function openEdit(row) { isEdit.value = true; Object.assign(form, { id: row.id, tagKey: row.tagKey, zhLabel: row.zhLabel, category: row.category }); formVisible.value = true }

async function handleSave() {
  if (!form.tagKey.trim() || !form.zhLabel.trim()) return ElMessage.error('Key和翻译不能为空')
  let res
  if (isEdit.value) res = await updateTag(form.id, { tagKey: form.tagKey, zhLabel: form.zhLabel, category: form.category })
  else res = await createTag({ tagKey: form.tagKey, zhLabel: form.zhLabel, category: form.category })
  if (res.code === 200) { ElMessage.success(isEdit.value ? '更新成功' : '创建成功'); formVisible.value = false; loadList() }
  else ElMessage.error(res.msg || '操作失败')
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除标签「${row.tagKey}」？`, '提示', { type: 'warning' })
  const res = await deleteTag(row.id)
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
.mono-text { font-family:'SF Mono',SFMono-Regular,Consolas,'Liberation Mono',Menlo,monospace; font-size:12px; color:#64748b; }
</style>