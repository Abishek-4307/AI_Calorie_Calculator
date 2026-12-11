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
import { formatUnitDisplay } from '@/utils/foodUnits'

const AppContext = createContext(null)

export const MEAL_SECTIONS = ['Breakfast', 'Lunch', 'Evening Snacks', 'Dinner']

function todayIsoDate() {
  return new Date().toISOString().slice(0, 10)
}

function emptyMealMap() {
  return {
    Breakfast: [],
    Lunch: [],
    'Evening Snacks': [],
    Dinner: [],
  }
}

function mapDiaryEntry(entry) {
  const grams = Number(entry.quantity_grams) || 100
  const unitName = entry.unit_name || 'grams'
  const unitQuantity =
    entry.unit_quantity != null ? Number(entry.unit_quantity) : Math.round(grams * 10) / 10
  const formattedQty =
    entry.serving_size_snapshot || formatUnitDisplay(unitQuantity, unitName, grams)
  return {
    id: entry.entry_id,
    entry_id: entry.entry_id,
    food_id: entry.food_id,
    meal_type: entry.meal_type,
    name: entry.food_name_snapshot,
    quantityValue: Number(entry.quantity) || 1,
    quantityGrams: Math.round(grams * 10) / 10,
    unitQuantity,
    unitName,
    servingSize: entry.serving_size_snapshot,
    quantity: formattedQty,
    calories: Math.round((Number(entry.total_calories) || 0) * 10) / 10,
    protein: Math.round((Number(entry.total_protein) || 0) * 10) / 10,
    carbs: Math.round((Number(entry.total_carbohydrates) || 0) * 10) / 10,
    fat: Math.round((Number(entry.total_fat) || 0) * 10) / 10,
    fiber: Math.round((Number(entry.total_fiber) || 0) * 10) / 10,
    source: entry.source || 'manual_search',
    consumedAt: entry.consumed_at,
  }
}

function groupDiaryEntries(entries) {
  const grouped = emptyMealMap()
  ;(entries || []).forEach((entry) => {
    const section = MEAL_SECTIONS.includes(entry.meal_type) ? entry.meal_type : 'Breakfast'
    grouped[section].push(mapDiaryEntry(entry))
  })
  return grouped
}

export function AppProvider({ children }) {
  const { isAuthenticated, user } = useAuth()

  const [profile, setProfile] = useState(INITIAL_USER_PROFILE)
  const [targets, setTargets] = useState({ ...INITIAL_TARGETS, fiber: 30 })
  const [meals, setMeals] = useState(INITIAL_MEAL_LOG)
  const [selectedDiaryDate, setSelectedDiaryDate] = useState(todayIsoDate)
  const [diarySummary, setDiarySummary] = useState(null)
  const [diaryLoading, setDiaryLoading] = useState(false)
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

  const loadDiaryForDate = useCallback(
    async (dateStr = selectedDiaryDate) => {
      if (!isAuthenticated) {
        setMeals(emptyMealMap())
        setDiarySummary(null)
        return null
      }
      setDiaryLoading(true)
      try {
        const [diaryRes, summaryRes] = await Promise.all([
          api.getDiary(dateStr),
          api.getDiarySummary(dateStr),
        ])
        if (diaryRes?.entries) {
          setMeals(groupDiaryEntries(diaryRes.entries))
        }
        if (summaryRes) {
          setDiarySummary(summaryRes)
          setTargets((prev) => ({
            ...prev,
            dailyCalories: summaryRes.daily_calorie_target,
            protein: Math.round(summaryRes.protein?.target ?? prev.protein),
            carbs: Math.round(summaryRes.carbohydrates?.target ?? prev.carbs),
            fat: Math.round(summaryRes.fat?.target ?? prev.fat),
            fiber: Math.round(summaryRes.fiber?.target ?? prev.fiber ?? 30),
          }))
        }
        return { diaryRes, summaryRes }
      } finally {
        setDiaryLoading(false)
      }
    },
    [isAuthenticated, selectedDiaryDate]
  )

  const refreshFromApi = useCallback(async () => {
    if (!isAuthenticated) {
      setProfile(INITIAL_USER_PROFILE)
      setMeals(emptyMealMap())
      setDiarySummary(null)
      setWeightHistory([])
      return
    }

    try {
      const [foodsRes, diaryRes, summaryRes, weightRes] = await Promise.all([
        api.getFoods({ page: 1, page_size: 200 }),
        api.getDiary(selectedDiaryDate),
        api.getDiarySummary(selectedDiaryDate),
        api.getWeightHistory(),
      ])

      if (foodsRes?.foods?.length) {
        setFoodsCatalog(foodsRes.foods)
      }

      if (diaryRes?.entries) {
        setMeals(groupDiaryEntries(diaryRes.entries))
      }

      if (summaryRes) {
        setDiarySummary(summaryRes)
        setTargets((prev) => ({
          ...prev,
          dailyCalories: summaryRes.daily_calorie_target,
          protein: Math.round(summaryRes.protein?.target ?? prev.protein),
          carbs: Math.round(summaryRes.carbohydrates?.target ?? prev.carbs),
          fat: Math.round(summaryRes.fat?.target ?? prev.fat),
          fiber: Math.round(summaryRes.fiber?.target ?? prev.fiber ?? 30),
        }))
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
  }, [isAuthenticated, selectedDiaryDate, user?.email, user?.full_name])

  useEffect(() => {
    refreshFromApi()
  }, [refreshFromApi])

  const totals = useMemo(() => {
    let calories = 0
    let protein = 0
    let carbs = 0
    let fat = 0
    let fiber = 0

    Object.values(meals).forEach((items) => {
      items.forEach((item) => {
        calories += Number(item.calories) || 0
        protein += Number(item.protein) || 0
        carbs += Number(item.carbs) || 0
        fat += Number(item.fat) || 0
        fiber += Number(item.fiber) || 0
      })
    })

    return {
      calories: Math.round(calories),
      protein: Math.round(protein * 10) / 10,
      carbs: Math.round(carbs * 10) / 10,
      fat: Math.round(fat * 10) / 10,
      fiber: Math.round(fiber * 10) / 10,
    }
  }, [meals])

  const addFoodToMeal = async (mealName, foodItem) => {
    const targetMeal = MEAL_SECTIONS.includes(mealName) ? mealName : 'Breakfast'
    const qtyGrams = Number(foodItem.quantity_grams ?? foodItem.quantityGrams)
    const unitQty = Number(foodItem.unit_quantity ?? foodItem.unitQuantity)
    const unitName = foodItem.unit_name || foodItem.unitName
    const qtyMultiplier = Number(foodItem.quantityMultiplier) || 1
    let entrySource = foodItem.source || 'manual_search'

    let foodId = foodItem.food_id
    if (!foodId) {
      entrySource = foodItem.source || 'custom_food_entry'
      const defaultGrams = qtyGrams > 0 ? qtyGrams : 100
      const createdFood = await api.createFood({
        food_name: foodItem.name,
        category: foodItem.category || 'Custom',
        serving_size: foodItem.quantity || foodItem.serving || `${defaultGrams} g`,
        default_serving_size: defaultGrams,
        default_serving_unit: foodItem.quantity || `${defaultGrams} g`,
        serving_unit: unitName || 'grams',
        unit_type: foodItem.unit_type || 'weight',
        reference_quantity: unitQty > 0 ? unitQty : defaultGrams,
        calories: Number(foodItem.calories) || 0,
        protein: Number(foodItem.protein) || 0,
        carbohydrates: Number(foodItem.carbs) || 0,
        fat: Number(foodItem.fat) || 0,
        fiber: Number(foodItem.fiber) || 0,
      })
      foodId = createdFood.food_id
      setFoodsCatalog((prev) => [...prev, createdFood])
    }

    const payload = {
      food_id: foodId,
      meal_type: targetMeal,
      source: entrySource,
      consumed_at: foodItem.consumed_at || selectedDiaryDate,
    }
    if (qtyGrams > 0) {
      payload.quantity_grams = qtyGrams
    }
    if (unitQty > 0) {
      payload.unit_quantity = unitQty
    }
    if (unitName) {
      payload.unit_name = unitName
    }
    if (!payload.quantity_grams && !payload.unit_quantity) {
      payload.quantity = qtyMultiplier
    }

    const savedEntry = await api.addDiaryEntry(payload)
    await loadDiaryForDate(selectedDiaryDate)
    return mapDiaryEntry(savedEntry)
  }

  const updateFoodInMeal = async (mealName, entryId, updatedFields) => {
    const nextMeal = updatedFields.meal_type || mealName
    const payload = { meal_type: nextMeal }

    if (updatedFields.unit_quantity !== undefined && Number(updatedFields.unit_quantity) > 0) {
      payload.unit_quantity = Number(updatedFields.unit_quantity)
      if (updatedFields.unit_name) payload.unit_name = updatedFields.unit_name
    } else if (updatedFields.quantity_grams !== undefined && Number(updatedFields.quantity_grams) > 0) {
      payload.quantity_grams = Number(updatedFields.quantity_grams)
    } else if (updatedFields.quantityValue !== undefined || updatedFields.quantity !== undefined) {
      payload.quantity = Number(updatedFields.quantityValue ?? updatedFields.quantity) || 1
    }

    const updated = await api.updateDiaryEntry(entryId, payload)
    await loadDiaryForDate(selectedDiaryDate)
    return mapDiaryEntry(updated)
  }

  const removeFoodFromMeal = async (_mealName, entryId) => {
    await api.deleteDiaryEntry(entryId)
    await loadDiaryForDate(selectedDiaryDate)
  }

  const changeDiaryDate = async (nextDate) => {
    const today = todayIsoDate()
    const safeDate = nextDate > today ? today : nextDate
    setSelectedDiaryDate(safeDate)
    await loadDiaryForDate(safeDate)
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
    selectedDiaryDate,
    changeDiaryDate,
    diarySummary,
    diaryLoading,
    loadDiaryForDate,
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
