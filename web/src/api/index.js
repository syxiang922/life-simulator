const BASE = ''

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

export const lifeDrawTalents = (data) => request('/api/life/draw-talents', { method: 'POST', body: JSON.stringify(data) })
export const lifeRefreshTalent = (data) => request('/api/life/refresh-talent', { method: 'POST', body: JSON.stringify(data) })
export const lifeMidGameDraw = (data) => request('/api/life/mid-game-draw', { method: 'POST', body: JSON.stringify(data) })
export const lifeMidGameSelect = (data) => request('/api/life/mid-game-select', { method: 'POST', body: JSON.stringify(data) })
export const lifeCreateGame = (data) => request('/api/life/create', { method: 'POST', body: JSON.stringify(data) })
export const lifeChoose = (data) => request('/api/life/choose', { method: 'POST', body: JSON.stringify(data) })
export const lifeFinish = (data) => request('/api/life/finish', { method: 'POST', body: JSON.stringify(data) })
export const lifeRestart = (data) => request('/api/life/restart', { method: 'POST', body: JSON.stringify(data) })
export const getLifeHistory = (params) => request('/api/life/history?' + new URLSearchParams(params))
export const getLifeHistoryDetail = (id) => request(`/api/life/history/${id}`)
export const deleteLifeHistory = (id) => request(`/api/life/history/${id}`, { method: 'DELETE' })
export const getMainlines = (world) => request(`/api/life/mainlines/${world}`)
export const selectMainline = (data) => request('/api/life/select-mainline', { method: 'POST', body: JSON.stringify(data) })
export const getMainlineSwitchAges = () => request('/api/life/mainline-switch-ages')
export const getLeaderboard = (params) => request('/api/life/leaderboard?' + new URLSearchParams(params))
export const getRandomCharacter = (params) => request('/api/life/random-character?' + new URLSearchParams(params))
