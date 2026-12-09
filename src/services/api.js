const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
const USER_ID_STORAGE_KEY = 'nutripulse_user_id'

export function getActiveUserId() {
  try {
    return localStorage.getItem(USER_ID_STORAGE_KEY)
  } catch {
    return null
  }
}

export function setActiveUserId(userId) {
  try {
    if (userId) {
      localStorage.setItem(USER_ID_STORAGE_KEY, String(userId))
    } else {
      localStorage.removeItem(USER_ID_STORAGE_KEY)
    }
  } catch {
    // Ignore storage unavailability
  }
}

async function parseErrorMessage(response) {
  try {
    const data = await response.json()
    if (typeof data?.detail === 'string') {
      return data.detail
    }
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      return data.detail.map((err) => err.msg || 'Validation error').join(', ')
    }
    if (data?.message) {
      return data.message
    }
  } catch {
    // Non-JSON response fallback
  }
  return `Request failed with status ${response.status}`
}

async function request(path, options = {}) {
  const isFormData = options.body instanceof FormData
  const userId = getActiveUserId()
  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...(userId ? { 'X-User-Id': userId } : {}),
    ...(options.headers || {}),
  }

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
    })
  } catch {
    throw new Error('Unable to reach backend server. Ensure FastAPI is running on port 8000.')
  }

  if (!response.ok) {
    const message = await parseErrorMessage(response)
    const error = new Error(message)
    error.status = response.status
    throw error
  }

  return response.json()
}

export const api = {
  baseUrl: API_BASE_URL,
  getActiveUserId,
  setActiveUserId,

  checkHealth: () => request('/api/health'),

  registerUser: (payload) =>
    request('/api/users/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  loginUser: (payload) =>
    request('/api/users/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getProfile: () => request('/api/profile'),

  saveProfile: (payload) =>
    request('/api/profile', {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  getDashboard: () => request('/api/dashboard'),

  getFoods: ({ search = '', category = '' } = {}) => {
    const params = new URLSearchParams()
    if (search.trim()) params.set('search', search.trim())
    if (category && category !== 'All') params.set('category', category)
    const query = params.toString()
    return request(`/api/foods${query ? `?${query}` : ''}`)
  },

  getFoodById: (foodId) => request(`/api/foods/${encodeURIComponent(foodId)}`),

  createFood: (payload) =>
    request('/api/foods', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  updateFood: (foodId, payload) =>
    request(`/api/foods/${encodeURIComponent(foodId)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  deleteFood: (foodId) =>
    request(`/api/foods/${encodeURIComponent(foodId)}`, {
      method: 'DELETE',
    }),

  getDiary: (entryDate = '') => {
    const query = entryDate ? `?entry_date=${encodeURIComponent(entryDate)}` : ''
    return request(`/api/diary${query}`)
  },

  addDiaryEntry: (payload) =>
    request('/api/diary', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  updateDiaryEntry: (entryId, payload) =>
    request(`/api/diary/${encodeURIComponent(entryId)}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  deleteDiaryEntry: (entryId) =>
    request(`/api/diary/${encodeURIComponent(entryId)}`, {
      method: 'DELETE',
    }),

  getWeightHistory: () => request('/api/weight'),

  addWeightRecord: (weight) =>
    request('/api/weight', {
      method: 'POST',
      body: JSON.stringify({ weight }),
    }),

  getDailyNutrition: () => request('/api/nutrition/daily'),

  calculateCalories: (payload) =>
    request('/api/calorie/calculate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  uploadScannerImage: (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return request('/api/scanner/upload', {
      method: 'POST',
      body: formData,
    })
  },

  analyzeScannerImage: (filename) =>
    request('/api/scanner/analyze', {
      method: 'POST',
      body: JSON.stringify({ filename }),
    }),
}
