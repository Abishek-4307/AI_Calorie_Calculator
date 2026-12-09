import React from 'react'
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { Loader2 } from 'lucide-react'
import { useAuth } from '@/context/AuthContext'

function AuthLoadingScreen() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-slate-50 text-slate-600">
      <Loader2 className="h-8 w-8 animate-spin text-emerald-600" />
      <p className="text-sm font-medium">Verifying your session...</p>
    </div>
  )
}

export function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth()
  const location = useLocation()

  if (isLoading) return <AuthLoadingScreen />
  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />
  }
  return <Outlet />
}

export function ProfileRequiredRoute() {
  const { isAuthenticated, isLoading, profileCompleted } = useAuth()
  const location = useLocation()

  if (isLoading) return <AuthLoadingScreen />
  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />
  }
  if (!profileCompleted) {
    return (
      <Navigate
        to="/profile"
        state={{ requireCompletion: true, from: location.pathname }}
        replace
      />
    )
  }
  return <Outlet />
}

export function PublicOnlyRoute() {
  const { isAuthenticated, isLoading, profileCompleted } = useAuth()

  if (isLoading) return <AuthLoadingScreen />
  if (isAuthenticated) {
    return <Navigate to={profileCompleted ? '/dashboard' : '/profile'} replace />
  }
  return <Outlet />
}

