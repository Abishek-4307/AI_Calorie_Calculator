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
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import { MEAL_SECTIONS, useApp } from '@/context/AppContext'
import {
  computeGramsFromUnit,
  computeScaledNutrition,
  formatNumberCompact,
  formatUnitDisplay,
  getFoodUnitMeta,
  getReferenceServingSummary,
  getUnitQuickPresets,
} from '@/utils/foodUnits'
import { toast } from 'sonner'

const MODAL_CATEGORIES = [
  'All',
  'South Indian',
  'North Indian',
  'Rice',
  'Protein',
  'Dairy',
  'Non-Veg',
  'Fruits',
  'Vegetables',
  'Snacks',
  'Beverages',
]

const DAIRY_NAMES = new Set([
  'milk',
  'toned milk',
  'curd',
  'buttermilk',
  'paneer',
  'low-fat paneer',
  'greek yogurt',
  'sweet lassi',
  'mango lassi',
  'badam milk',
])

export function AddFoodModal({ open, onOpenChange, defaultMeal = 'Breakfast' }) {
  const { addFoodToMeal, foodsCatalog } = useApp()
  const [mealOverride, setMealOverride] = useState(null)
  const meal = mealOverride ?? defaultMeal
  const [mode, setMode] = useState('preset')
  const [categoryFilter, setCategoryFilter] = useState('All')
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedFoodKey, setSelectedFoodKey] = useState('')
  const [unitQtyOverride, setUnitQtyOverride] = useState('')
  const [isSaving, setIsSaving] = useState(false)
  const [customFood, setCustomFood] = useState({
    name: '',
    quantity: '100',
    unitName: 'grams',
    calories: '',
    protein: '',
    carbs: '',
    fat: '',
    fiber: '',
  })

  const filteredFoods = useMemo(() => {
    const q = searchTerm.trim().toLowerCase()
    return foodsCatalog
      .filter((item) => {
        const name = (item.food_name || item.name || '').toLowerCase()
        const cat = (item.category || '').toLowerCase()
        const prep = (item.preparation_method || '').toLowerCase()

        if (categoryFilter === 'Dairy') {
          if (cat !== 'dairy' && !DAIRY_NAMES.has(name)) return false
        } else if (categoryFilter === 'Non-Veg') {
          if (item.is_vegetarian !== false) return false
        } else if (categoryFilter !== 'All' && cat !== categoryFilter.toLowerCase()) {
          return false
        }

        if (!q) return true
        return name.includes(q) || cat.includes(q) || prep.includes(q)
      })
      .slice(0, 160)
  }, [categoryFilter, foodsCatalog, searchTerm])

  const selectedFood = useMemo(() => {
    const match = filteredFoods.find(
      (item) => String(item.food_id ?? item.id) === String(selectedFoodKey)
    )
    return match || filteredFoods[0] || null
  }, [filteredFoods, selectedFoodKey])

  const unitMeta = useMemo(() => getFoodUnitMeta(selectedFood), [selectedFood])
  const refSummary = useMemo(
    () => (selectedFood ? getReferenceServingSummary(selectedFood) : null),
    [selectedFood]
  )
  const quickPresets = useMemo(
    () => (selectedFood ? getUnitQuickPresets(selectedFood) : []),
    [selectedFood]
  )

  const effectiveUnitQty = useMemo(() => {
    if (unitQtyOverride !== '') return unitQtyOverride
    return String(unitMeta.referenceQuantity)
  }, [unitMeta.referenceQuantity, unitQtyOverride])

  const computedGrams = useMemo(() => {
    if (!selectedFood) return 0
    return computeGramsFromUnit(selectedFood, effectiveUnitQty)
  }, [effectiveUnitQty, selectedFood])

  const previewNutrition = useMemo(() => {
    if (!selectedFood || !computedGrams || computedGrams <= 0) return null
    return computeScaledNutrition(selectedFood, computedGrams)
  }, [computedGrams, selectedFood])

  const handleClose = (nextOpen) => {
    if (!nextOpen) {
      setMealOverride(null)
      setSearchTerm('')
      setCategoryFilter('All')
      setSelectedFoodKey('')
      setUnitQtyOverride('')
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
      const unitQty = Number(effectiveUnitQty)
      if (!Number.isFinite(unitQty) || unitQty <= 0) {
        toast.error(`Please enter a valid quantity in ${unitMeta.servingUnit}.`)
        return
      }
      if (!Number.isFinite(computedGrams) || computedGrams <= 0 || computedGrams > 5000) {
        toast.error('Calculated portion weight must be between 1 g and 5,000 g.')
        return
      }

      const displayServing = formatUnitDisplay(unitQty, unitMeta.servingUnit, computedGrams)
      setIsSaving(true)
      try {
        await addFoodToMeal(meal, {
          food_id: selectedFood.food_id,
          name: selectedFood.food_name || selectedFood.name,
          quantity: displayServing,
          quantity_grams: computedGrams,
          unit_quantity: unitQty,
          unit_name: unitMeta.servingUnit,
          calories: previewNutrition?.calories ?? selectedFood.calories,
          protein: previewNutrition?.protein ?? selectedFood.protein,
          carbs: previewNutrition?.carbs ?? (selectedFood.carbohydrates ?? selectedFood.carbs),
          fat: previewNutrition?.fat ?? selectedFood.fat,
          fiber: previewNutrition?.fiber ?? (selectedFood.fiber ?? 0),
          source: 'manual_search',
        })
        toast.success(
          `Added ${selectedFood.food_name || selectedFood.name} (${displayServing}) to ${meal}`
        )
        handleClose(false)
      } catch (err) {
        toast.error(err?.response?.data?.detail || err.message || 'Could not add food entry.')
      } finally {
        setIsSaving(false)
      }
      return
    }

    const customQty = Number(customFood.quantity)
    const customCals = Number(customFood.calories)
    if (!customFood.name.trim() || !Number.isFinite(customCals) || customCals < 0) {
      toast.error('Please enter a food name and valid calorie amount.')
      return
    }
    if (!Number.isFinite(customQty) || customQty <= 0) {
      toast.error('Please enter a valid quantity (> 0).')
      return
    }

    const unitType =
      customFood.unitName === 'ml'
        ? 'volume'
        : customFood.unitName === 'grams'
          ? 'weight'
          : 'count'
    const approxGrams =
      unitType === 'weight' || unitType === 'volume' ? customQty : customQty * 50
    const customDisplay = formatUnitDisplay(customQty, customFood.unitName, approxGrams)

    setIsSaving(true)
    try {
      await addFoodToMeal(meal, {
        name: customFood.name.trim(),
        quantity: customDisplay,
        quantity_grams: approxGrams,
        unit_quantity: customQty,
        unit_name: customFood.unitName,
        unit_type: unitType,
        calories: customCals,
        protein: Number(customFood.protein) || 0,
        carbs: Number(customFood.carbs) || 0,
        fat: Number(customFood.fat) || 0,
        fiber: Number(customFood.fiber) || 0,
        source: 'custom_food_entry',
      })
      toast.success(`Added ${customFood.name.trim()} (${customDisplay}) to ${meal}`)
      setCustomFood({
        name: '',
        quantity: '100',
        unitName: 'grams',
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
      <DialogContent className="max-w-xl max-h-[90vh] overflow-y-auto" onClose={() => handleClose(false)}>
        <DialogHeader>
          <DialogTitle>Add Food to Diary</DialogTitle>
          <DialogDescription>
            Search foods by category, enter natural unit quantities (pieces, slices, grams, or ml),
            and preview nutrition before logging.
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
              {/* Category Filter Chips */}
              <div className="flex flex-wrap gap-1.5">
                {MODAL_CATEGORIES.map((cat) => {
                  const active = categoryFilter === cat
                  return (
                    <button
                      key={cat}
                      type="button"
                      onClick={() => {
                        setCategoryFilter(cat)
                        setSelectedFoodKey('')
                        setUnitQtyOverride('')
                      }}
                      className={`rounded-full border px-2.5 py-1 text-[11px] font-medium transition-colors cursor-pointer ${
                        active
                          ? 'border-emerald-600 bg-emerald-600 text-white'
                          : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      {cat}
                    </button>
                  )
                })}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="modal-search">Search Food</Label>
                <div className="relative">
                  <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
                  <Input
                    id="modal-search"
                    className="pl-9"
                    placeholder="Type food name (e.g. Idli, Dosa, Rice, Milk, Chicken)..."
                    value={searchTerm}
                    onChange={(e) => {
                      setSearchTerm(e.target.value)
                      setSelectedFoodKey('')
                      setUnitQtyOverride('')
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
                      setUnitQtyOverride('')
                    }}
                  >
                    {filteredFoods.length === 0 ? (
                      <option value="">No matching foods</option>
                    ) : (
                      filteredFoods.map((food) => {
                        const key = String(food.food_id ?? food.id)
                        const label = food.food_name || food.name
                        const summary = getReferenceServingSummary(food)
                        return (
                          <option key={key} value={key}>
                            {label} — {summary.calories} kcal / {summary.shortLabel}
                          </option>
                        )
                      })
                    )}
                  </Select>
                </div>

                <div className="space-y-1.5">
                  <Label htmlFor="modal-qty">Quantity ({unitMeta.servingUnit})</Label>
                  <Input
                    id="modal-qty"
                    type="number"
                    step={unitMeta.unitType === 'count' ? '0.5' : '5'}
                    min={unitMeta.unitType === 'count' ? '0.25' : '1'}
                    max="5000"
                    value={effectiveUnitQty}
                    onChange={(e) => setUnitQtyOverride(e.target.value)}
                  />
                </div>
              </div>

              {selectedFood && refSummary ? (
                <div className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-slate-900">
                        {selectedFood.food_name || selectedFood.name}
                      </span>
                      <Badge variant="soft">{unitMeta.servingUnit}</Badge>
                      <Badge variant="outline">{selectedFood.category}</Badge>
                    </div>
                    <span className="text-slate-500 tabular-nums">
                      Ref: {refSummary.shortLabel} = {refSummary.calories} kcal
                    </span>
                  </div>

                  {/* Quick Unit Presets */}
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="text-[11px] text-slate-500">Quick qty:</span>
                    {quickPresets.map((preset) => (
                      <button
                        key={preset.label}
                        type="button"
                        onClick={() => setUnitQtyOverride(String(preset.unitQuantity))}
                        className={`rounded-md border px-2 py-0.5 text-[11px] font-medium transition-colors cursor-pointer ${
                          Number(effectiveUnitQty) === preset.unitQuantity
                            ? 'border-emerald-600 bg-emerald-600 text-white'
                            : 'border-slate-200 bg-white text-slate-700 hover:border-emerald-300 hover:bg-emerald-50'
                        }`}
                      >
                        {preset.label}
                      </button>
                    ))}
                  </div>
                </div>
              ) : null}

              {previewNutrition ? (
                <div className="space-y-1.5 rounded-xl border border-emerald-100 bg-emerald-50/50 p-3">
                  <div className="flex items-center justify-between text-[11px] font-medium text-emerald-900">
                    <span>
                      Nutrition for{' '}
                      {formatUnitDisplay(Number(effectiveUnitQty), unitMeta.servingUnit, computedGrams)}
                    </span>
                    <span className="tabular-nums text-emerald-700">
                      {formatNumberCompact(computedGrams)} g base weight
                    </span>
                  </div>
                  <div className="grid grid-cols-5 gap-2 text-center text-xs">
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
                </div>
              ) : null}
            </div>
          ) : (
            <div className="space-y-3">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="space-y-1.5 sm:col-span-1">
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
                    type="number"
                    step="0.5"
                    min="0.25"
                    placeholder="150"
                    value={customFood.quantity}
                    onChange={(e) => setCustomFood({ ...customFood, quantity: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="custom-unit">Unit</Label>
                  <Select
                    id="custom-unit"
                    value={customFood.unitName}
                    onChange={(e) => setCustomFood({ ...customFood, unitName: e.target.value })}
                  >
                    <option value="grams">grams</option>
                    <option value="ml">ml</option>
                    <option value="pieces">pieces</option>
                    <option value="slices">slices</option>
                  </Select>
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
