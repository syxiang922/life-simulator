/**
 * API 接口层 —— 人生模拟器前后端通信模块
 * 封装所有与后端交互的 HTTP 请求函数
 */
const BASE = ''

function getDeviceId() {
  let id = localStorage.getItem('life_device_id')
  if (!id) {
    id = 'dev_' + Date.now().toString(36) + '_' + Math.random().toString(36).substring(2, 10)
    localStorage.setItem('life_device_id', id)
  }
  return id
}

async function request(url, options = {}) {
  const headers = { 'Content-Type': 'application/json', 'X-Device-Id': getDeviceId(), ...options.headers }
  const resp = await fetch(BASE + url, {
    headers,
    ...options,
  })
  const contentType = resp.headers.get('content-type') || ''
  if (contentType.includes('application/json')) {
    return await resp.json()
  }
  return resp
}

// 抽取初始天赋卡牌
export const lifeDrawTalents = (data) => request('/api/life/draw-talents', { method: 'POST', body: JSON.stringify(data) })
// 刷新（换一张）指定天赋卡
export const lifeRefreshTalent = (data) => request('/api/life/refresh-talent', { method: 'POST', body: JSON.stringify(data) })
// 游戏中途抽取天赋
export const lifeMidGameDraw = (data) => request('/api/life/mid-game-draw', { method: 'POST', body: JSON.stringify(data) })
// 游戏中途选择天赋
export const lifeMidGameSelect = (data) => request('/api/life/mid-game-select', { method: 'POST', body: JSON.stringify(data) })
// 创建新游戏
export const lifeCreateGame = (data) => request('/api/life/create', { method: 'POST', body: JSON.stringify(data) })
// 做出人生选择
export const lifeChoose = (data) => request('/api/life/choose', { method: 'POST', body: JSON.stringify(data) })
// 结束游戏并获取结局
export const lifeFinish = (data) => request('/api/life/finish', { method: 'POST', body: JSON.stringify(data) })
// 重新开始游戏（标记为已结束）
export const lifeRestart = (data) => request('/api/life/restart', { method: 'POST', body: JSON.stringify(data) })
// 检查IP是否有进行中的游戏
export const checkIpGame = () => request('/api/life/check-ip')
// 继续进行中的游戏
export const continueGame = (gameId) => request(`/api/life/continue/${gameId}`)
// 获取排行榜数据
export const getLeaderboard = (params) => request('/api/life/leaderboard?' + new URLSearchParams(params))
export const getTags = () => request('/api/tags')

