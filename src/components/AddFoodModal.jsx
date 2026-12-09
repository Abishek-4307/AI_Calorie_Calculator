import React, { useState } from 'react'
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
  const [selectedFoodKey, setSelectedFoodKey] = useState('')
  const [quantityMultiplier, setQuantityMultiplier] = useState('1')
  const [isSaving, setIsSaving] = useState(false)
  const [customFood, setCustomFood] = useState({
    name: '',
    quantity: '1 serving',
    calories: '',
    protein: '',
    carbs: '',
    fat: '',
  })

  const firstFood = foodsCatalog[0]
  const activeKey = selectedFoodKey || String(firstFood?.food_id ?? firstFood?.id ?? '')

  const handleClose = (nextOpen) => {
    if (!nextOpen) {
      setMealOverride(null)
      setQuantityMultiplier('1')
    }
    onOpenChange(nextOpen)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (mode === 'preset') {
      const food = foodsCatalog.find(
        (item) => String(item.food_id ?? item.id) === String(activeKey)
      )
      if (!food) return
      const qty = Number(quantityMultiplier)
      if (!qty || qty <= 0) {
        toast.error('Quantity multiplier must be greater than 0.')
        return
      }

      setIsSaving(true)
      try {
        await addFoodToMeal(meal, {
          food_id: food.food_id,
          name: food.food_name || food.name,
          quantity: food.serving_size || food.serving,
          quantityMultiplier: qty,
          calories: food.calories,
          protein: food.protein,
          carbs: food.carbohydrates ?? food.carbs,
          fat: food.fat,
          fiber: food.fiber ?? 0,
        })
        toast.success(`Added ${food.food_name || food.name} to ${meal}`)
        handleClose(false)
      } catch (err) {
        toast.error(err.message || 'Could not add food entry.')
      } finally {
        setIsSaving(false)
      }
      return
    }

    if (!customFood.name.trim() || !customFood.calories) {
      toast.error('Please enter a food name and calorie amount.')
      return
    }

    setIsSaving(true)
    try {
      await addFoodToMeal(meal, {
        ...customFood,
        quantityMultiplier: 1,
      })
      toast.success(`Added ${customFood.name} to ${meal}`)
      setCustomFood({
        name: '',
        quantity: '1 serving',
        calories: '',
        protein: '',
        carbs: '',
        fat: '',
      })
      handleClose(false)
    } catch (err) {
      toast.error(err.message || 'Could not save custom food entry.')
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
            Log a food from the PostgreSQL food database or add a custom food item.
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
            <Label htmlFor="modal-meal">Meal Section</Label>
            <Select id="modal-meal" value={meal} onChange={(e) => setMealOverride(e.target.value)}>
              {MEAL_SECTIONS.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </Select>
          </div>

          {mode === 'preset' ? (
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="space-y-1.5 sm:col-span-2">
                <Label htmlFor="modal-food">Choose Food</Label>
                <Select
                  id="modal-food"
                  value={activeKey}
                  onChange={(e) => setSelectedFoodKey(e.target.value)}
                >
                  {foodsCatalog.map((food) => {
                    const key = String(food.food_id ?? food.id)
                    const label = food.food_name || food.name
                    const serving = food.serving_size || food.serving
                    return (
                      <option key={key} value={key}>
                        {label} ({food.calories} kcal • {serving})
                      </option>
                    )
                  })}
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="modal-qty">Servings</Label>
                <Input
                  id="modal-qty"
                  type="number"
                  step="0.25"
                  min="0.25"
                  value={quantityMultiplier}
                  onChange={(e) => setQuantityMultiplier(e.target.value)}
                />
              </div>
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
                  <Label htmlFor="custom-qty">Serving Size</Label>
                  <Input
                    id="custom-qty"
                    placeholder="e.g., 150g"
                    value={customFood.quantity}
                    onChange={(e) => setCustomFood({ ...customFood, quantity: e.target.value })}
                  />
                </div>
              </div>
              <div className="grid grid-cols-4 gap-2">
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
                  <Label htmlFor="custom-pro">Protein (g)</Label>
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
                  <Label htmlFor="custom-carb">Carbs (g)</Label>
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
                  <Label htmlFor="custom-fat">Fat (g)</Label>
                  <Input
                    id="custom-fat"
                    type="number"
                    min="0"
                    placeholder="8"
                    value={customFood.fat}
                    onChange={(e) => setCustomFood({ ...customFood, fat: e.target.value })}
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
