import React, { createContext, useContext, useMemo, useState } from 'react'
import {
  INITIAL_MEAL_LOG,
  INITIAL_TARGETS,
  INITIAL_USER_PROFILE,
  WEIGHT_HISTORY_DATA,
} from '@/data/dashboardData'

const AppContext = createContext(null)

export const MEAL_SECTIONS = ['Breakfast', 'Lunch', 'Evening Snacks', 'Dinner']

export function AppProvider({ children }) {
  const [profile, setProfile] = useState(INITIAL_USER_PROFILE)
  const [targets, setTargets] = useState(INITIAL_TARGETS)
  const [meals, setMeals] = useState(INITIAL_MEAL_LOG)
  const [weightHistory, setWeightHistory] = useState(WEIGHT_HISTORY_DATA)
  const [settings, setSettings] = useState({
    unitSystem: 'metric',
    mealReminders: true,
    weeklySummary: true,
    aiScanTips: true,
    goalMilestones: true,
    theme: 'light',
    compactMode: false,
  })

  const totals = useMemo(() => {
    let calories = 0
    let protein = 0
    let carbs = 0
    let fat = 0

    Object.values(meals).forEach((items) => {
      items.forEach((item) => {
        calories += Number(item.calories) || 0
        protein += Number(item.protein) || 0
        carbs += Number(item.carbs) || 0
        fat += Number(item.fat) || 0
      })
    })

    return {
      calories: Math.round(calories),
      protein: Math.round(protein),
      carbs: Math.round(carbs),
      fat: Math.round(fat),
    }
  }, [meals])

  const addFoodToMeal = (mealName, foodItem) => {
    const targetMeal = MEAL_SECTIONS.includes(mealName) ? mealName : 'Breakfast'
    const newEntry = {
      id: `log-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
      name: foodItem.name,
      quantity: foodItem.quantity || foodItem.serving || '1 serving',
      calories: Math.round(Number(foodItem.calories) || 0),
      protein: Math.round(Number(foodItem.protein) || 0),
      carbs: Math.round(Number(foodItem.carbs) || 0),
      fat: Math.round(Number(foodItem.fat) || 0),
    }

    setMeals((prev) => ({
      ...prev,
      [targetMeal]: [...prev[targetMeal], newEntry],
    }))
    return newEntry
  }

  const updateFoodInMeal = (mealName, foodId, updatedFields) => {
    setMeals((prev) => ({
      ...prev,
      [mealName]: prev[mealName].map((item) =>
        item.id === foodId
          ? {
              ...item,
              ...updatedFields,
              calories: Math.round(Number(updatedFields.calories ?? item.calories) || 0),
              protein: Math.round(Number(updatedFields.protein ?? item.protein) || 0),
              carbs: Math.round(Number(updatedFields.carbs ?? item.carbs) || 0),
              fat: Math.round(Number(updatedFields.fat ?? item.fat) || 0),
            }
          : item
      ),
    }))
  }

  const removeFoodFromMeal = (mealName, foodId) => {
    setMeals((prev) => ({
      ...prev,
      [mealName]: prev[mealName].filter((item) => item.id !== foodId),
    }))
  }

  const logWeight = (weightValue) => {
    const numeric = Number(weightValue)
    if (!numeric || numeric <= 0) return
    setProfile((prev) => ({ ...prev, currentWeight: numeric }))
    const todayLabel = new Date().toLocaleDateString('en-US', { month: 'short', day: '2-digit' })
    setWeightHistory((prev) => [
      ...prev,
      {
        week: `Week ${prev.length + 1}`,
        date: todayLabel,
        weight: numeric,
        caloriesAvg: totals.calories || 2100,
      },
    ])
  }

  const value = {
    profile,
    setProfile,
    targets,
    setTargets,
    meals,
    totals,
    addFoodToMeal,
    updateFoodInMeal,
    removeFoodFromMeal,
    weightHistory,
    logWeight,
    settings,
    setSettings,
  }

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>
}

export function useApp() {
  const ctx = useContext(AppContext)
  if (!ctx) {
    throw new Error('useApp must be used inside AppProvider')
  }
  return ctx
}

