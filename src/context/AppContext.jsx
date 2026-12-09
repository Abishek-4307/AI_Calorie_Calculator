import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import {
  INITIAL_MEAL_LOG,
  INITIAL_TARGETS,
  INITIAL_USER_PROFILE,
  WEIGHT_HISTORY_DATA,
} from '@/data/dashboardData'
import { SAMPLE_FOODS } from '@/data/sampleFoods'
import { useAuth } from '@/context/AuthContext'
import { api } from '@/services/api'

const AppContext = createContext(null)

export const MEAL_SECTIONS = ['Breakfast', 'Lunch', 'Evening Snacks', 'Dinner']

function emptyMealMap() {
  return {
    Breakfast: [],
    Lunch: [],
    'Evening Snacks': [],
    Dinner: [],
  }
}

function mapDiaryEntry(entry) {
  return {
    id: entry.entry_id,
    entry_id: entry.entry_id,
    food_id: entry.food_id,
    meal_type: entry.meal_type,
    name: entry.food_name_snapshot,
    quantityValue: Number(entry.quantity) || 1,
    servingSize: entry.serving_size_snapshot,
    quantity: `${entry.quantity} × ${entry.serving_size_snapshot}`,
    calories: Math.round(Number(entry.total_calories) || 0),
    protein: Math.round(Number(entry.total_protein) || 0),
    carbs: Math.round(Number(entry.total_carbohydrates) || 0),
    fat: Math.round(Number(entry.total_fat) || 0),
    fiber: Math.round(Number(entry.total_fiber) || 0),
  }
}

export function AppProvider({ children }) {
  const { isAuthenticated, user } = useAuth()

  const [profile, setProfile] = useState(INITIAL_USER_PROFILE)
  const [targets, setTargets] = useState(INITIAL_TARGETS)
  const [meals, setMeals] = useState(INITIAL_MEAL_LOG)
  const [foodsCatalog, setFoodsCatalog] = useState(SAMPLE_FOODS)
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

  const refreshFromApi = useCallback(async () => {
    if (!isAuthenticated) {
      setProfile(INITIAL_USER_PROFILE)
      setMeals(emptyMealMap())
      setWeightHistory([])
      return
    }

    try {
      const [foodsRes, diaryRes, weightRes] = await Promise.all([
        api.getFoods({ page: 1, page_size: 200 }),
        api.getDiary(),
        api.getWeightHistory(),
      ])

      if (foodsRes?.foods?.length) {
        setFoodsCatalog(foodsRes.foods)
      }

      if (diaryRes?.entries) {
        const grouped = emptyMealMap()
        diaryRes.entries.forEach((entry) => {
          const section = MEAL_SECTIONS.includes(entry.meal_type) ? entry.meal_type : 'Breakfast'
          grouped[section].push(mapDiaryEntry(entry))
        })
        setMeals(grouped)
      }

      if (weightRes?.records) {
        const mappedWeights = weightRes.records.map((rec, idx) => ({
          record_id: rec.record_id,
          week: `Log ${idx + 1}`,
          date: new Date(rec.recorded_at).toLocaleDateString('en-US', {
            month: 'short',
            day: '2-digit',
          }),
          weight: rec.weight,
          caloriesAvg: diaryRes?.total_calories ? Math.round(diaryRes.total_calories) : 2100,
        }))
        setWeightHistory(mappedWeights)
      }
    } catch {
      // Keep fallback state if backend is unreachable
    }

    try {
      const profileRes = await api.getMyProfile()
      setProfile((prev) => ({
        ...prev,
        fullName: profileRes.name,
        email: user?.email || prev.email,
        age: profileRes.age,
        gender: profileRes.gender,
        height: profileRes.height,
        currentWeight: profileRes.current_weight,
        targetWeight: profileRes.target_weight,
        activityLevel: profileRes.activity_level,
        fitnessGoal: profileRes.fitness_goal,
      }))
    } catch {
      setProfile((prev) => ({
        ...prev,
        fullName: user?.full_name || prev.fullName,
        email: user?.email || prev.email,
      }))
    }
  }, [isAuthenticated, user?.email, user?.full_name])

  useEffect(() => {
    refreshFromApi()
  }, [refreshFromApi])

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

  const addFoodToMeal = async (mealName, foodItem) => {
    const targetMeal = MEAL_SECTIONS.includes(mealName) ? mealName : 'Breakfast'
    const qtyMultiplier = Number(foodItem.quantityMultiplier) || 1

    let foodId = foodItem.food_id
    if (!foodId) {
      const createdFood = await api.createFood({
        food_name: foodItem.name,
        category: foodItem.category || 'Custom',
        serving_size: foodItem.quantity || foodItem.serving || '1 serving',
        calories: Number(foodItem.calories) || 0,
        protein: Number(foodItem.protein) || 0,
        carbohydrates: Number(foodItem.carbs) || 0,
        fat: Number(foodItem.fat) || 0,
        fiber: Number(foodItem.fiber) || 0,
      })
      foodId = createdFood.food_id
      setFoodsCatalog((prev) => [...prev, createdFood])
    }

    const savedEntry = await api.addDiaryEntry({
      food_id: foodId,
      meal_type: targetMeal,
      quantity: qtyMultiplier,
    })

    const mapped = mapDiaryEntry(savedEntry)
    setMeals((prev) => ({
      ...prev,
      [targetMeal]: [...prev[targetMeal], mapped],
    }))
    return mapped
  }

  const updateFoodInMeal = async (mealName, foodId, updatedFields) => {
    const nextMeal = updatedFields.meal_type || mealName
    const nextQty = Number(updatedFields.quantityValue ?? updatedFields.quantity) || 1

    const updated = await api.updateDiaryEntry(foodId, {
      meal_type: nextMeal,
      quantity: nextQty,
    })
    const mapped = mapDiaryEntry(updated)
    setMeals((prev) => {
      const withoutOld = {
        ...prev,
        [mealName]: prev[mealName].filter((item) => item.id !== foodId),
      }
      return {
        ...withoutOld,
        [nextMeal]: [...withoutOld[nextMeal], mapped],
      }
    })
    return mapped
  }

  const removeFoodFromMeal = async (mealName, foodId) => {
    await api.deleteDiaryEntry(foodId)
    setMeals((prev) => ({
      ...prev,
      [mealName]: prev[mealName].filter((item) => item.id !== foodId),
    }))
  }

  const logWeight = async (weightValue) => {
    const numeric = Number(weightValue)
    if (!numeric || numeric <= 0) return

    const saved = await api.addWeightRecord(numeric)
    const labelDate = new Date(saved.recorded_at).toLocaleDateString('en-US', {
      month: 'short',
      day: '2-digit',
    })
    setProfile((prev) => ({ ...prev, currentWeight: saved.weight }))
    setWeightHistory((prev) => [
      ...prev,
      {
        record_id: saved.record_id,
        week: `Log ${prev.length + 1}`,
        date: labelDate,
        weight: saved.weight,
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
    foodsCatalog,
    totals,
    addFoodToMeal,
    updateFoodInMeal,
    removeFoodFromMeal,
    weightHistory,
    logWeight,
    refreshFromApi,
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
