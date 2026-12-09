import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, setCsrfToken } from '@/services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(true)

  const refreshAuth = useCallback(async () => {
    setIsLoading(true)
    try {
      const me = await api.getMe()
      setUser(me)
      return me
    } catch {
      setUser(null)
      return null
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshAuth()
  }, [refreshAuth])

  const login = async ({ email, password }) => {
    const response = await api.loginUser({ email, password })
    if (response?.csrf_token) {
      setCsrfToken(response.csrf_token)
    }
    setUser(response.user)
    return response
  }

  const register = async ({ full_name, email, password, confirm_password }) => {
    return api.registerUser({ full_name, email, password, confirm_password })
  }

  const logout = async () => {
    try {
      await api.logoutUser()
    } finally {
      setCsrfToken(null)
      setUser(null)
    }
  }

  const changePassword = async (payload) => {
    return api.changePassword(payload)
  }

  const markProfileCompleted = useCallback((updatedName) => {
    setUser((prev) =>
      prev
        ? {
            ...prev,
            full_name: updatedName || prev.full_name,
            profile_completed: true,
          }
        : prev
    )
  }, [])

  const value = {
    user,
    isAuthenticated: Boolean(user),
    isLoading,
    profileCompleted: Boolean(user?.profile_completed),
    login,
    register,
    logout,
    changePassword,
    refreshAuth,
    markProfileCompleted,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider')
  }
  return ctx
}

