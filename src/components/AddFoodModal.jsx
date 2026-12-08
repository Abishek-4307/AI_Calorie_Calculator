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
import { SAMPLE_FOODS } from '@/data/sampleFoods'
import { toast } from 'sonner'

export function AddFoodModal({ open, onOpenChange, defaultMeal = 'Breakfast' }) {
  const { addFoodToMeal } = useApp()
  const [mealOverride, setMealOverride] = useState(null)
  const meal = mealOverride ?? defaultMeal
  const [mode, setMode] = useState('preset')
  const [selectedFoodId, setSelectedFoodId] = useState(SAMPLE_FOODS[0].id)
  const [customFood, setCustomFood] = useState({
    name: '',
    quantity: '1 serving',
    calories: '',
    protein: '',
    carbs: '',
    fat: '',
  })

  const handleClose = (nextOpen) => {
    if (!nextOpen) {
      setMealOverride(null)
    }
    onOpenChange(nextOpen)
  }

  const handleSubmit = (e) => {
    e.preventDefault()

    if (mode === 'preset') {
      const food = SAMPLE_FOODS.find((item) => item.id === selectedFoodId)
      if (!food) return
      addFoodToMeal(meal, {
        name: food.name,
        quantity: food.serving,
        calories: food.calories,
        protein: food.protein,
        carbs: food.carbs,
        fat: food.fat,
      })
      toast.success(`Added ${food.name} to ${meal}`)
      handleClose(false)
      return
    }

    if (!customFood.name.trim() || !customFood.calories) {
      toast.error('Please enter a food name and calorie amount.')
      return
    }

    addFoodToMeal(meal, customFood)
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
  }

  return (
    <Dialog open={open} onOpenChange={handleClose}>
      <DialogContent onClose={() => handleClose(false)}>
        <DialogHeader>
          <DialogTitle>Add Food to Diary</DialogTitle>
          <DialogDescription>
            Quickly log a sample food item or enter custom nutrition values.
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
              From Food List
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
            <div className="space-y-1.5">
              <Label htmlFor="modal-food">Choose Food</Label>
              <Select
                id="modal-food"
                value={selectedFoodId}
                onChange={(e) => setSelectedFoodId(e.target.value)}
              >
                {SAMPLE_FOODS.map((food) => (
                  <option key={food.id} value={food.id}>
                    {food.name} ({food.calories} kcal • {food.serving})
                  </option>
                ))}
              </Select>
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
                  <Label htmlFor="custom-qty">Quantity</Label>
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
            <Button type="submit">Add to Diary</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
