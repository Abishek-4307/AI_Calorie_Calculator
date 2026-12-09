import React, { useMemo, useState } from 'react'
import { Search } from 'lucide-react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import { MEAL_SECTIONS, useApp } from '@/context/AppContext'
import { toast } from 'sonner'

export function AddFoodModal({ open, onOpenChange, defaultMeal = 'Breakfast' }) {
  const { addFoodToMeal, foodsCatalog } = useApp()
  const [mealOverride, setMealOverride] = useState(null)
  const meal = mealOverride ?? defaultMeal
  const [mode, setMode] = useState('preset')
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedFoodKey, setSelectedFoodKey] = useState('')
  const [gramsOverride, setGramsOverride] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [customFood, setCustomFood] = useState({
    name: '',
    grams: '100',
    calories: '',
    protein: '',
    carbs: '',
    fat: '',
    fiber: '',
  })

  const filteredFoods = useMemo(() => {
    const q = searchTerm.trim().toLowerCase()
    if (!q) return foodsCatalog.slice(0, 60)
    return foodsCatalog
      .filter((item) => {
        const name = (item.food_name || item.name || '').toLowerCase()
        const cat = (item.category || '').toLowerCase()
        return name.includes(q) || cat.includes(q)
      })
      .slice(0, 60)
  }, [foodsCatalog, searchTerm])

  const selectedFood = useMemo(() => {
    const match = filteredFoods.find(
      (item) => String(item.food_id ?? item.id) === String(selectedFoodKey)
    )
    return match || filteredFoods[0] || foodsCatalog[0] || null
  }, [filteredFoods, foodsCatalog, selectedFoodKey])

  const effectiveGrams = useMemo(() => {
    if (gramsOverride !== '') return gramsOverride
    return String(selectedFood?.default_serving_size || 100)
  }, [gramsOverride, selectedFood])

  const previewNutrition = useMemo(() => {
    if (!selectedFood) return null
    const g = Number(effectiveGrams)
    if (!Number.isFinite(g) || g <= 0) return null
    const factor = g / 100
    const cal100 = selectedFood.calories_per_100g ?? selectedFood.calories ?? 0
    const pro100 = selectedFood.protein_per_100g ?? selectedFood.protein ?? 0
    const carb100 = selectedFood.carbohydrates_per_100g ?? selectedFood.carbohydrates ?? selectedFood.carbs ?? 0
    const fat100 = selectedFood.fat_per_100g ?? selectedFood.fat ?? 0
    const fib100 = selectedFood.fiber_per_100g ?? selectedFood.fiber ?? 0
    return {
      calories: Math.round(cal100 * factor * 10) / 10,
      protein: Math.round(pro100 * factor * 10) / 10,
      carbs: Math.round(carb100 * factor * 10) / 10,
      fat: Math.round(fat100 * factor * 10) / 10,
      fiber: Math.round(fib100 * factor * 10) / 10,
    }
  }, [effectiveGrams, selectedFood])

  const handleClose = (nextOpen) => {
    if (!nextOpen) {
      setMealOverride(null)
      setSearchTerm('')
      setGramsOverride('')
    }
    onOpenChange(nextOpen)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (isSaving) return

    if (mode === 'preset') {
      if (!selectedFood) {
        toast.error('Please select a food from the database.')
        return
      }
      const g = Number(effectiveGrams)
      if (!Number.isFinite(g) || g <= 0 || g > 5000) {
        toast.error('Please enter a valid quantity in grams (1 to 5000 g).')
        return
      }

      setIsSaving(true)
      try {
        await addFoodToMeal(meal, {
          food_id: selectedFood.food_id,
          name: selectedFood.food_name || selectedFood.name,
          quantity: `${g} g`,
          quantity_grams: g,
          calories: previewNutrition?.calories ?? selectedFood.calories,
          protein: previewNutrition?.protein ?? selectedFood.protein,
          carbs: previewNutrition?.carbs ?? (selectedFood.carbohydrates ?? selectedFood.carbs),
          fat: previewNutrition?.fat ?? selectedFood.fat,
          fiber: previewNutrition?.fiber ?? (selectedFood.fiber ?? 0),
          source: 'manual_search',
        })
        toast.success(`Added ${selectedFood.food_name || selectedFood.name} (${g} g) to ${meal}`)
        handleClose(false)
      } catch (err) {
        toast.error(err?.response?.data?.detail || err.message || 'Could not add food entry.')
      } finally {
        setIsSaving(false)
      }
      return
    }

    const customGrams = Number(customFood.grams)
    const customCals = Number(customFood.calories)
    if (!customFood.name.trim() || !Number.isFinite(customCals) || customCals < 0) {
      toast.error('Please enter a food name and valid calorie amount.')
      return
    }
    if (!Number.isFinite(customGrams) || customGrams <= 0) {
      toast.error('Please enter a valid serving weight in grams (> 0).')
      return
    }

    setIsSaving(true)
    try {
      await addFoodToMeal(meal, {
        name: customFood.name.trim(),
        quantity: `${customGrams} g`,
        quantity_grams: customGrams,
        calories: customCals,
        protein: Number(customFood.protein) || 0,
        carbs: Number(customFood.carbs) || 0,
        fat: Number(customFood.fat) || 0,
        fiber: Number(customFood.fiber) || 0,
        source: 'custom_food_entry',
      })
      toast.success(`Added ${customFood.name.trim()} to ${meal}`)
      setCustomFood({
        name: '',
        grams: '100',
        calories: '',
        protein: '',
        carbs: '',
        fat: '',
        fiber: '',
      })
      handleClose(false)
    } catch (err) {
      toast.error(err?.response?.data?.detail || err.message || 'Could not save custom food entry.')
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent onClose={() => handleClose(false)}>
        <DialogHeader>
          <DialogTitle>Add Food to Diary</DialogTitle>
          <DialogDescription>
            Search the PostgreSQL food database, enter gram weight, preview nutrition, or add a custom item.
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-2 rounded-xl bg-slate-100 p-1">
            <button
              type="button"
              onClick={() => setMode('preset')}
              className={`rounded-lg py-1.5 text-xs font-semibold transition-all cursor-pointer ${
                mode === 'preset' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
              }`}
            >
              From Food Database
            </button>
            <button
              type="button"
              onClick={() => setMode('custom')}
              className={`rounded-lg py-1.5 text-xs font-semibold transition-all cursor-pointer ${
                mode === 'custom' ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-600'
              }`}
            >
              Custom Entry
            </button>
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="modal-meal">Meal Category</Label>
            <Select id="modal-meal" value={meal} onChange={(e) => setMealOverride(e.target.value)}>
              {MEAL_SECTIONS.map((m) => (
                <option key={m} value={m}>
                  {m === 'Evening Snacks' ? 'Evening Snacks / Snacks' : m}
                </option>
              ))}
            </Select>
          </div>

          {mode === 'preset' ? (
            <div className="space-y-3">
              <div className="space-y-1.5">
                <Label htmlFor="modal-search">Search Food</Label>
                <div className="relative">
                  <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <Input
                    id="modal-search"
                    className="pl-9"
                    placeholder="Type food name (e.g. Idli, White Rice, Chapati)..."
                    value={searchTerm}
                    onChange={(e) => {
                      setSearchTerm(e.target.value)
                      setSelectedFoodKey('')
                      setGramsOverride('')
                    }}
                  />
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                <div className="space-y-1.5 sm:col-span-2">
                  <Label htmlFor="modal-food">Matching Food ({filteredFoods.length})</Label>
                  <Select
                    id="modal-food"
                    value={String(selectedFood?.food_id ?? selectedFood?.id ?? '')}
                    onChange={(e) => {
                      setSelectedFoodKey(e.target.value)
                      setGramsOverride('')
                    }}
                  >
                    {filteredFoods.length === 0 ? (
                      <option value="">No matching foods</option>
                    ) : (
                      filteredFoods.map((food) => {
                        const key = String(food.food_id ?? food.id)
                        const label = food.food_name || food.name
                        return (
                          <option key={key} value={key}>
                            {label} ({food.calories_per_100g ?? food.calories} kcal / 100g)
                          </option>
                        )
                      })
                    )}
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="modal-grams">Quantity (g)</Label>
                  <Input
                    id="modal-grams"
                    type="number"
                    step="5"
                    min="1"
                    max="5000"
                    value={effectiveGrams}
                    onChange={(e) => setGramsOverride(e.target.value)}
                  />
                </div>
              </div>

              {previewNutrition ? (
                <div className="grid grid-cols-5 gap-2 rounded-xl border border-emerald-100 bg-emerald-50/50 p-3 text-center text-xs">
                  <div>
                    <p className="text-slate-500">Calories</p>
                    <p className="font-bold text-slate-900">{previewNutrition.calories}</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Protein</p>
                    <p className="font-bold text-emerald-700">{previewNutrition.protein}g</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Carbs</p>
                    <p className="font-bold text-amber-700">{previewNutrition.carbs}g</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Fat</p>
                    <p className="font-bold text-sky-700">{previewNutrition.fat}g</p>
                  </div>
                  <div>
                    <p className="text-slate-500">Fiber</p>
                    <p className="font-bold text-purple-700">{previewNutrition.fiber}g</p>
                  </div>
                </div>
              ) : null}
            </div>
          ) : (
            <div className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <div className="space-y-1.5">
                  <Label htmlFor="custom-name">Food Name</Label>
                  <Input
                    id="custom-name"
                    placeholder="e.g., Paneer Bhurji"
                    value={customFood.name}
                    onChange={(e) => setCustomFood({ ...customFood, name: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="custom-grams">Weight (g)</Label>
                  <Input
                    id="custom-grams"
                    type="number"
                    min="1"
                    placeholder="150"
                    value={customFood.grams}
                    onChange={(e) => setCustomFood({ ...customFood, grams: e.target.value })}
                  />
                </div>
              </div>
              <div className="grid grid-cols-5 gap-2">
                <div className="space-y-1.5">
                  <Label htmlFor="custom-kcal">Calories</Label>
                  <Input
                    id="custom-kcal"
                    type="number"
                    min="0"
                    placeholder="250"
                    value={customFood.calories}
                    onChange={(e) => setCustomFood({ ...customFood, calories: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="custom-pro">Protein</Label>
                  <Input
                    id="custom-pro"
                    type="number"
                    min="0"
                    placeholder="18"
                    value={customFood.protein}
                    onChange={(e) => setCustomFood({ ...customFood, protein: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="custom-carb">Carbs</Label>
                  <Input
                    id="custom-carb"
                    type="number"
                    min="0"
                    placeholder="22"
                    value={customFood.carbs}
                    onChange={(e) => setCustomFood({ ...customFood, carbs: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="custom-fat">Fat</Label>
                  <Input
                    id="custom-fat"
                    type="number"
                    min="0"
                    placeholder="8"
                    value={customFood.fat}
                    onChange={(e) => setCustomFood({ ...customFood, fat: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="custom-fib">Fiber</Label>
                  <Input
                    id="custom-fib"
                    type="number"
                    min="0"
                    placeholder="3"
                    value={customFood.fiber}
                    onChange={(e) => setCustomFood({ ...customFood, fiber: e.target.value })}
                  />
                </div>
              </div>
            </div>
          )}

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => handleClose(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={isSaving}>
              {isSaving ? 'Saving...' : 'Add to Diary'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
