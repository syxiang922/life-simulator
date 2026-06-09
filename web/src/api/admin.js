const BASE = ''

async function request(url, options = {}) {
  const token = localStorage.getItem('admin_token')
  const headers = { 'Content-Type': 'application/json', ...options.headers }
  if (token) headers['Authorization'] = `Bearer ${token}`
  const resp = await fetch(BASE + url, { ...options, headers })
  const data = await resp.json()
  if (resp.status === 401) {
    localStorage.removeItem('admin_token')
    throw new Error('登录已过期')
  }
  return data
}

export const adminCheck = () => request('/api/admin/check')

export const listEvents = (params) => request('/api/admin/events?' + new URLSearchParams(params))
export const getEvent = (id) => request(`/api/admin/events/${id}`)
export const createEvent = (data) => request('/api/admin/events', { method: 'POST', body: JSON.stringify(data) })
export const updateEvent = (id, data) => request(`/api/admin/events/${id}`, { method: 'PUT', body: JSON.stringify(data) })
export const deleteEvent = (id) => request(`/api/admin/events/${id}`, { method: 'DELETE' })

export const listTalents = (params) => request('/api/admin/talents?' + new URLSearchParams(params))
export const getTalent = (id) => request(`/api/admin/talents/${id}`)
export const createTalent = (data) => request('/api/admin/talents', { method: 'POST', body: JSON.stringify(data) })
export const updateTalent = (id, data) => request(`/api/admin/talents/${id}`, { method: 'PUT', body: JSON.stringify(data) })
export const deleteTalent = (id) => request(`/api/admin/talents/${id}`, { method: 'DELETE' })

export const listGames = (params) => request('/api/admin/games?' + new URLSearchParams(params))
export const getGame = (id) => request(`/api/admin/games/${id}`)
export const updateGame = (id, data) => request(`/api/admin/games/${id}`, { method: 'PUT', body: JSON.stringify(data) })
export const deleteGame = (id) => request(`/api/admin/games/${id}`, { method: 'DELETE' })

export const getAIConfig = () => request('/api/admin/ai-config')
export const updateAIConfig = (data) => request('/api/admin/ai-config', { method: 'PUT', body: JSON.stringify(data) })

export const listTags = (params) => request('/api/admin/tags?' + new URLSearchParams(params || {}))
export const createTag = (data) => request('/api/admin/tags', { method: 'POST', body: JSON.stringify(data) })
export const updateTag = (id, data) => request(`/api/admin/tags/${id}`, { method: 'PUT', body: JSON.stringify(data) })
export const deleteTag = (id) => request(`/api/admin/tags/${id}`, { method: 'DELETE' })
