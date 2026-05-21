/**
 * API 接口层 —— 人生模拟器前后端通信模块
 * 封装所有与后端交互的 HTTP 请求函数
 */
const BASE = ''

// 通用请求封装，自动处理 JSON 响应
async function request(url, options = {}) {
  const resp = await fetch(BASE + url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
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
// 重新开始游戏
export const lifeRestart = (data) => request('/api/life/restart', { method: 'POST', body: JSON.stringify(data) })
// 获取排行榜数据
export const getLeaderboard = (params) => request('/api/life/leaderboard?' + new URLSearchParams(params))

