<template>
  <div>
    <div style="display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap">
      <el-select v-model="filters.world" placeholder="世界" clearable style="width:120px" @change="loadList">
        <el-option label="现代都市" value="modern" /><el-option label="凡人修仙" value="xianxia" /><el-option label="八字世界" value="bazi" />
      </el-select>
      <el-select v-model="filters.isFinished" placeholder="状态" clearable style="width:120px" @change="loadList">
        <el-option label="进行中" value="0" /><el-option label="已结束" value="1" />
      </el-select>
      <el-button type="primary" @click="loadList">查询</el-button>
    </div>
    <el-table :data="list" border stripe size="small" v-loading="loading">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="gameId" label="GameID" width="140" show-overflow-tooltip />
      <el-table-column prop="world" label="世界" width="90" />
      <el-table-column prop="nickname" label="昵称" width="100" />
      <el-table-column prop="gender" label="性别" width="60" />
      <el-table-column prop="age" label="年龄" width="60" />
      <el-table-column label="状态" width="80">
        <template #default="{row}"><el-tag :type="row.is_finished?'danger':'success'" size="small">{{ row.is_finished?'已结束':'进行中' }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="score" label="评分" width="70" />
      <el-table-column prop="ending_title_name" label="称号" width="120" show-overflow-tooltip />
      <el-table-column prop="created_at" label="创建时间" width="150" />
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{row}">
          <el-button link type="primary" size="small" @click="openDetail(row)">详情</el-button>
          <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>
    <div style="display:flex;justify-content:right;margin-top:12px">
      <el-pagination small background layout="prev,pager,next,total" :total="total" :page-size="pageSize" v-model:current-page="page" @current-change="loadList" />
    </div>

    <el-dialog v-model="detailVisible" title="游戏详情" width="700px" destroy-on-close>
      <el-descriptions :column="2" border size="small" v-if="detail">
        <el-descriptions-item label="GameID">{{ detail.gameId }}</el-descriptions-item>
        <el-descriptions-item label="世界">{{ detail.world }}</el-descriptions-item>
        <el-descriptions-item label="昵称">{{ detail.nickname }}</el-descriptions-item>
        <el-descriptions-item label="性别">{{ detail.gender }}</el-descriptions-item>
        <el-descriptions-item label="年龄">{{ detail.age }}</el-descriptions-item>
        <el-descriptions-item label="状态">{{ detail.is_finished?'已结束':'进行中' }}</el-descriptions-item>
        <el-descriptions-item label="评分">{{ detail.score }}</el-descriptions-item>
        <el-descriptions-item label="称号">{{ detail.ending_title_name }}</el-descriptions-item>
        <el-descriptions-item label="属性" :span="2"><pre style="margin:0;font-size:12px">{{ JSON.stringify(detail.attrs, null, 2) }}</pre></el-descriptions-item>
        <el-descriptions-item label="天赋" :span="2">{{ (detail.talents||[]).map(t=>t.name||t).join('、') }}</el-descriptions-item>
        <el-descriptions-item label="人生状态" :span="2"><pre style="margin:0;font-size:12px">{{ JSON.stringify(detail.life_state, null, 2) }}</pre></el-descriptions-item>
      </el-descriptions>
      <h4 style="margin:16px 0 8px">时间线</h4>
      <el-timeline v-if="detail && detail.timeline">
        <el-timeline-item v-for="(t,i) in detail.timeline" :key="i" :timestamp="t.age+'岁'" placement="top">
          {{ t.event }}
          <div v-if="t.attrChange && Object.keys(t.attrChange).length" style="color:#999;font-size:12px">
            属性变化: {{ JSON.stringify(t.attrChange) }}
          </div>
        </el-timeline-item>
      </el-timeline>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { listGames, getGame, deleteGame } from '../../api/admin'
import { ElMessage, ElMessageBox } from 'element-plus'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const filters = reactive({ world: '', isFinished: '' })

const detailVisible = ref(false)
const detail = ref(null)

onMounted(loadList)

async function loadList() {
  loading.value = true
  const params = { page: page.value, pageSize }
  if (filters.world) params.world = filters.world
  if (filters.isFinished !== '') params.isFinished = filters.isFinished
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
