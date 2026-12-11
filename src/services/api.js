import axios from 'axios'

const rawApiUrl = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '')
const API_BASE_URL = rawApiUrl || 'http://localhost:8000'
const CSRF_STORAGE_KEY = 'nutripulse_csrf_token'

let inMemoryCsrfToken = null

export function setCsrfToken(token) {
  inMemoryCsrfToken = token || null
  if (typeof window !== 'undefined' && window.sessionStorage) {
    if (token) {
      window.sessionStorage.setItem(CSRF_STORAGE_KEY, token)
    } else {
      window.sessionStorage.removeItem(CSRF_STORAGE_KEY)
    }
  }
}

function getCookieValue(name) {
  if (typeof document === 'undefined') return null
  const prefix = `${name}=`
  const parts = document.cookie.split(';').map((c) => c.trim())
  for (const part of parts) {
    if (part.startsWith(prefix)) {
      return decodeURIComponent(part.slice(prefix.length))
    }
  }
  return null
}

function resolveCsrfToken() {
  if (inMemoryCsrfToken) return inMemoryCsrfToken
  if (typeof window !== 'undefined' && window.sessionStorage) {
    const stored = window.sessionStorage.getItem(CSRF_STORAGE_KEY)
    if (stored) return stored
  }
  return getCookieValue('csrf_token')
}

function extractErrorMessage(error) {
  if (error.code === 'ECONNABORTED') {
    return 'The request timed out while waiting for the NutriPulse server. Please try again.'
  }
  if (!error.response) {
    return 'Unable to reach the NutriPulse API server. Please check your connection and try again.'
  }
  const data = error.response.data
  if (typeof data?.detail === 'string') {
    return data.detail
  }
  if (Array.isArray(data?.detail) && data.detail.length > 0) {
    return data.detail.map((item) => item.msg || 'Validation error').join(', ')
  }
  if (data?.message) {
    return data.message
  }
  return `Request failed with status ${error.response.status}`
}

const http = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 30000,
})

http.interceptors.request.use((config) => {
  const method = (config.method || 'get').toLowerCase()
  if (['post', 'put', 'patch', 'delete'].includes(method)) {
    const csrfToken = resolveCsrfToken()
    if (csrfToken) {
      config.headers['X-CSRF-Token'] = csrfToken
    }
  }
  return config
})

http.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const normalized = new Error(extractErrorMessage(error))
    normalized.status = error.response?.status
    normalized.code = error.code
    normalized.isTimeout = error.code === 'ECONNABORTED'
    normalized.isNetworkError = !error.response && error.code !== 'ECONNABORTED'
    normalized.detail = error.response?.data?.detail
    return Promise.reject(normalized)
  }
)

export const api = {
  baseUrl: API_BASE_URL,

  checkHealth: () => http.get('/api/health'),

  registerUser: (payload) => http.post('/api/auth/register', payload),

  loginUser: (payload) => http.post('/api/auth/login', payload),

  getMe: () => http.get('/api/auth/me'),

  logoutUser: () => http.post('/api/auth/logout'),

  changePassword: (payload) => http.post('/api/auth/change-password', payload),

  getMyProfile: () => http.get('/api/profile/me'),

  createProfile: (payload) => http.post('/api/profile', payload),

  saveProfile: (payload) => http.put('/api/profile', payload),

  getDashboard: () => http.get('/api/dashboard'),

  getDashboardSummary: (params = {}) => http.get('/api/dashboard/summary', { params }),

  getDashboardMeals: (params = {}) => http.get('/api/dashboard/meals', { params }),

  getDashboardWeight: () => http.get('/api/dashboard/weight'),

  getDashboardRecent: ({ page = 1, limit = 8 } = {}) =>
    http.get('/api/dashboard/recent', { params: { page, limit } }),

  getWeeklyAnalytics: (startDate = '') =>
    http.get('/api/analytics/weekly', { params: startDate ? { start_date: startDate } : {} }),

  getMonthlyAnalytics: ({ year, month } = {}) =>
    http.get('/api/analytics/monthly', {
      params: year && month ? { year, month } : {},
    }),

  getFoods: ({ search = '', category = '', page = 1, page_size = 24 } = {}) => {
    const params = { page, page_size }
    if (search.trim()) params.search = search.trim()
    if (category && category !== 'All') params.category = category
    return http.get('/api/foods', { params })
  },

  searchFoods: ({ q = '', page = 1, page_size = 24 } = {}) =>
    http.get('/api/foods/search', { params: { q, page, page_size } }),

  getFoodsByCategory: (category, { page = 1, page_size = 24 } = {}) =>
    http.get(`/api/foods/category/${encodeURIComponent(category)}`, {
      params: { page, page_size },
    }),

  calculateFoodNutrition: (payload) => http.post('/api/foods/calculate', payload),

  getFavoriteFoods: ({ page = 1, page_size = 50 } = {}) =>
    http.get('/api/foods/favorites', { params: { page, page_size } }),

  addFavoriteFood: (foodId) => http.post(`/api/foods/${encodeURIComponent(foodId)}/favorite`),

  removeFavoriteFood: (foodId) => http.delete(`/api/foods/${encodeURIComponent(foodId)}/favorite`),

  getFoodById: (foodId) => http.get(`/api/foods/${encodeURIComponent(foodId)}`),

  createFood: (payload) => http.post('/api/foods', payload),

  updateFood: (foodId, payload) => http.put(`/api/foods/${encodeURIComponent(foodId)}`, payload),

  deleteFood: (foodId) => http.delete(`/api/foods/${encodeURIComponent(foodId)}`),

  getDiary: (date = '') => {
    const params = date ? { date } : {}
    return http.get('/api/diary', { params })
  },

  getDiarySummary: (date = '') => {
    const params = date ? { date } : {}
    return http.get('/api/diary/summary', { params })
  },

  getDiaryHistory: ({ start_date = '', end_date = '', page = 1, page_size = 30 } = {}) => {
    const params = { page, page_size }
    if (start_date) params.start_date = start_date
    if (end_date) params.end_date = end_date
    return http.get('/api/diary/history', { params })
  },

  addDiaryEntry: (payload) => http.post('/api/diary', payload),

  updateDiaryEntry: (entryId, payload) =>
    http.put(`/api/diary/${encodeURIComponent(entryId)}`, payload),

  deleteDiaryEntry: (entryId) => http.delete(`/api/diary/${encodeURIComponent(entryId)}`),

  getWeightHistory: () => http.get('/api/weight'),

  addWeightRecord: (weight) => http.post('/api/weight', { weight }),

  getDailyNutrition: () => http.get('/api/nutrition/daily'),

  getNutritionSummary: () => http.get('/api/nutrition/summary'),

  calculateNutrition: (payload) => http.post('/api/nutrition/calculate', payload),

  updateNutritionPreferences: (payload) => http.put('/api/nutrition/preferences', payload),

  getNutritionHistory: (limit = 8) => http.get('/api/nutrition/history', { params: { limit } }),

  logWaterIntake: (payload) => http.post('/api/nutrition/water', payload),

  resetTodayWater: () => http.delete('/api/nutrition/water/today'),

  getCalorieSummary: () => http.get('/api/calorie/summary'),

  calculateCalories: (payload) => http.post('/api/calorie/calculate', payload),

  updateCaloriePreferences: (payload) => http.put('/api/calorie/preferences', payload),

  getCalorieHistory: (limit = 8) => http.get('/api/calorie/history', { params: { limit } }),

  uploadScannerImage: (file) => {
    const formData = new FormData()
    formData.append('file', file)
    return http.post('/api/scanner/upload', formData)
  },

  analyzeScannerImage: (filename) => http.post('/api/scanner/analyze', { filename }),

  getScannerStatus: () => http.get('/api/scanner/status'),

  getScannerClasses: () => http.get('/api/scanner/classes'),

  predictFoodImage: (file, onUploadProgress) => {
    const formData = new FormData()
    formData.append('file', file)
    return http.post('/api/scanner/predict', formData, {
      timeout: 45000,
      onUploadProgress: (progressEvent) => {
        if (!onUploadProgress || !progressEvent.total) return
        const pct = Math.min(100, Math.round((progressEvent.loaded * 100) / progressEvent.total))
        onUploadProgress(pct)
      },
    })
  },

  getPortionStatus: () => http.get('/api/scanner/portion-status'),

  analyzeFoodPortion: (file, options = {}, onUploadProgress) => {
    const formData = new FormData()
    formData.append('file', file)
    if (options.reference_object) formData.append('reference_object', options.reference_object)
    if (options.reference_known_cm) {
      formData.append('reference_known_cm', String(options.reference_known_cm))
    }
    if (options.estimated_depth_cm) {
      formData.append('estimated_depth_cm', String(options.estimated_depth_cm))
    }
    if (options.confirmed_food_id) {
      formData.append('confirmed_food_id', String(options.confirmed_food_id))
    }
    if (options.confirmed_food_name) {
      formData.append('confirmed_food_name', options.confirmed_food_name)
    }
    return http.post('/api/scanner/analyze-portion', formData, {
      timeout: 45000,
      onUploadProgress: (progressEvent) => {
        if (!onUploadProgress || !progressEvent.total) return
        const pct = Math.min(100, Math.round((progressEvent.loaded * 100) / progressEvent.total))
        onUploadProgress(pct)
      },
    })
  },

  recalculatePortion: (payload) => http.post('/api/scanner/recalculate-portion', payload),
}
