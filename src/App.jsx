import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Toaster } from 'sonner'
import { AppProvider } from '@/context/AppContext'
import { DashboardLayout } from '@/layouts/DashboardLayout'

import LandingPage from '@/pages/LandingPage'
import LoginPage from '@/pages/LoginPage'
import RegisterPage from '@/pages/RegisterPage'
import Dashboard from '@/pages/Dashboard'
import Profile from '@/pages/Profile'
import CalorieCalculator from '@/pages/CalorieCalculator'
import NutritionCalculator from '@/pages/NutritionCalculator'
import FoodScanner from '@/pages/FoodScanner'
import FoodDatabase from '@/pages/FoodDatabase'
import FoodDiary from '@/pages/FoodDiary'
import ProgressTracker from '@/pages/ProgressTracker'
import Reports from '@/pages/Reports'
import Settings from '@/pages/Settings'

export default function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          <Route element={<DashboardLayout />}>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/calorie-calculator" element={<CalorieCalculator />} />
            <Route path="/nutrition-calculator" element={<NutritionCalculator />} />
            <Route path="/food-scanner" element={<FoodScanner />} />
            <Route path="/food-database" element={<FoodDatabase />} />
            <Route path="/food-diary" element={<FoodDiary />} />
            <Route path="/progress-tracker" element={<ProgressTracker />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/settings" element={<Settings />} />
          </Route>

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        <Toaster position="top-right" richColors closeButton />
      </BrowserRouter>
    </AppProvider>
  )
}
