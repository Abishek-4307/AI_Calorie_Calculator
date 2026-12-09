import React, { Suspense, lazy } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Toaster } from 'sonner'
import { AuthProvider } from '@/context/AuthContext'
import { AppProvider } from '@/context/AppContext'
import { DashboardLayout } from '@/layouts/DashboardLayout'
import {
  ProfileRequiredRoute,
  ProtectedRoute,
  PublicOnlyRoute,
} from '@/components/ProtectedRoute'

import LandingPage from '@/pages/LandingPage'
import LoginPage from '@/pages/LoginPage'
import RegisterPage from '@/pages/RegisterPage'

const Dashboard = lazy(() => import('@/pages/Dashboard'))
const Profile = lazy(() => import('@/pages/Profile'))
const CalorieCalculator = lazy(() => import('@/pages/CalorieCalculator'))
const NutritionCalculator = lazy(() => import('@/pages/NutritionCalculator'))
const FoodScanner = lazy(() => import('@/pages/FoodScanner'))
const FoodDatabase = lazy(() => import('@/pages/FoodDatabase'))
const FoodDiary = lazy(() => import('@/pages/FoodDiary'))
const ProgressTracker = lazy(() => import('@/pages/ProgressTracker'))
const Reports = lazy(() => import('@/pages/Reports'))
const Settings = lazy(() => import('@/pages/Settings'))

function PageFallback() {
  return (
    <div className="flex min-h-[45vh] items-center justify-center text-sm text-slate-500">
      Loading page...
    </div>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <AppProvider>
        <BrowserRouter>
          <Suspense fallback={<PageFallback />}>
            <Routes>
              <Route path="/" element={<LandingPage />} />

              <Route element={<PublicOnlyRoute />}>
                <Route path="/login" element={<LoginPage />} />
                <Route path="/register" element={<RegisterPage />} />
              </Route>

              <Route element={<ProtectedRoute />}>
                <Route element={<DashboardLayout />}>
                  <Route path="/dashboard" element={<Dashboard />} />
                  <Route path="/profile" element={<Profile />} />
                  <Route path="/food-scanner" element={<FoodScanner />} />
                  <Route path="/food-database" element={<FoodDatabase />} />
                  <Route path="/food-diary" element={<FoodDiary />} />
                  <Route path="/progress-tracker" element={<ProgressTracker />} />
                  <Route path="/reports" element={<Reports />} />
                  <Route path="/settings" element={<Settings />} />

                  <Route element={<ProfileRequiredRoute />}>
                    <Route path="/calorie-calculator" element={<CalorieCalculator />} />
                    <Route path="/nutrition-calculator" element={<NutritionCalculator />} />
                  </Route>
                </Route>
              </Route>

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Suspense>
          <Toaster position="top-right" richColors closeButton />
        </BrowserRouter>
      </AppProvider>
    </AuthProvider>
  )
}
