import React, { useCallback, useEffect, useState } from 'react'
import {
  Calculator,
  ChevronLeft,
  ChevronRight,
  Heart,
  Info,
  Loader2,
  Plus,
  Search,
  X,
} from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { FoodCard } from '@/components/FoodCard'
import { SAMPLE_FOODS } from '@/data/sampleFoods'
import { MEAL_SECTIONS, useApp } from '@/context/AppContext'
import { api } from '@/services/api'
import {
  formatNumberCompact,
  formatUnitDisplay,
  getFoodUnitMeta,
} from '@/utils/foodUnits'
import { toast } from 'sonner'

const CATEGORY_TABS = [
  'All',
  'Favourites',
  'South Indian',
  'North Indian',
  'Rice',
  'Protein',
  'Dairy',
  'Non-Vegetarian',
  'Fruits',
  'Vegetables',
  'Snacks',
  'Beverages',
]

const CATEGORY_THUMBNAILS = {
  'South Indian': SAMPLE_FOODS.find((f) => f.category === 'Indian Food')?.image,
  'North Indian': SAMPLE_FOODS.find((f) => f.name.includes('Paneer'))?.image,
  Rice: SAMPLE_FOODS.find((f) => f.category === 'Rice and Cereals')?.image,
  Protein: SAMPLE_FOODS.find((f) => f.category === 'Meat and Fish')?.image,
  Fruits: SAMPLE_FOODS.find((f) => f.category === 'Fruits')?.image,
  Vegetables: SAMPLE_FOODS.find((f) => f.category === 'Vegetables')?.image,
  Snacks: SAMPLE_FOODS.find((f) => f.category === 'Snacks')?.image,
  Beverages: SAMPLE_FOODS.find((f) => f.category === 'Dairy')?.image,
}

function normalizeFood(item) {
  const name = item.food_name || item.name
  return {
    id: item.food_id ?? item.id,
    food_id: item.food_id,
    name,
    category: item.category,
    serving: item.serving_size || item.serving || item.default_serving_unit,
    calories: item.calories,
    protein: item.protein,
    carbs: item.carbohydrates ?? item.carbs,
    fat: item.fat,
    fiber: item.fiber ?? 0,
    calories_per_100g: item.calories_per_100g ?? item.calories,
    protein_per_100g: item.protein_per_100g ?? item.protein,
    carbs_per_100g: item.carbohydrates_per_100g ?? item.carbohydrates ?? item.carbs,
    fat_per_100g: item.fat_per_100g ?? item.fat,
    fiber_per_100g: item.fiber_per_100g ?? item.fiber ?? 0,
    default_serving_size: item.default_serving_size ?? 100,
    default_serving_unit: item.default_serving_unit ?? item.serving_size ?? '100 g',
    serving_unit: item.serving_unit,
    unit_type: item.unit_type,
    reference_quantity: item.reference_quantity,
    grams_per_unit: item.grams_per_unit,
    serving_options: item.serving_options || [
      { label: item.default_serving_unit || '100 g', grams: item.default_serving_size || 100 },
      { label: '100 g', grams: 100 },
      { label: '150 g', grams: 150 },
      { label: '200 g', grams: 200 },
    ],
    is_vegetarian: item.is_vegetarian ?? true,
    preparation_method: item.preparation_method || '',
    is_favorite: Boolean(item.is_favorite),
    image: CATEGORY_THUMBNAILS[item.category] || SAMPLE_FOODS[0].image,
  }
}

export default function FoodDatabase() {
  const { addFoodToMeal, targets } = useApp()

  const [searchQuery, setSearchQuery] = useState('')
  const [activeCategory, setActiveCategory] = useState('All')
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const [totalPages, setTotalPages] = useState(1)
  const [foods, setFoods] = useState([])
  const [suggestions, setSuggestions] = useState([])
  const [showSuggestions, setShowSuggestions] = useState(false)
  const [isLoading, setIsLoading] = useState(true)

  // Food Details & Quantity Calculator Modal state
  const [selectedFood, setSelectedFood] = useState(null)
  const [unitMode, setUnitMode] = useState('unit') // 'unit' | 'grams' | 'serving'
  const [quantityInput, setQuantityInput] = useState('1')
  const [selectedServingIdx, setSelectedServingIdx] = useState('0')
  const [calculatedResult, setCalculatedResult] = useState(null)
  const [isCalculating, setIsCalculating] = useState(false)
  const [modalMeal, setModalMeal] = useState('Lunch')

  const fetchFoods = useCallback(async () => {
    setIsLoading(true)
    try {
      let res
      if (activeCategory === 'Favourites') {
        res = await api.getFavoriteFoods({ page, page_size: 24 })
        const mapped = (res.foods || []).map(normalizeFood).filter((f) =>
          searchQuery.trim()
            ? f.name.toLowerCase().includes(searchQuery.trim().toLowerCase())
            : true
        )
        setFoods(mapped)
        setTotal(mapped.length)
        setTotalPages(1)
      } else if (searchQuery.trim() && activeCategory === 'All') {
        res = await api.searchFoods({ q: searchQuery.trim(), page, page_size: 24 })
        setFoods((res.foods || []).map(normalizeFood))
        setTotal(res.total ?? 0)
        setTotalPages(res.total_pages ?? 1)
      } else if (activeCategory !== 'All' && !searchQuery.trim()) {
        res = await api.getFoodsByCategory(activeCategory, { page, page_size: 24 })
        setFoods((res.foods || []).map(normalizeFood))
        setTotal(res.total ?? 0)
        setTotalPages(res.total_pages ?? 1)
      } else {
        res = await api.getFoods({
          search: searchQuery,
          category: activeCategory,
          page,
          page_size: 24,
        })
        setFoods((res.foods || []).map(normalizeFood))
        setTotal(res.total ?? 0)
        setTotalPages(res.total_pages ?? 1)
      }
    } catch (err) {
      toast.error(err.message || 'Unable to load foods from database.')
      setFoods([])
    } finally {
      setIsLoading(false)
    }
  }, [searchQuery, activeCategory, page])

  useEffect(() => {
    fetchFoods()
  }, [fetchFoods])

  // Search suggestions query
  useEffect(() => {
    const q = searchQuery.trim()
    if (q.length < 2) {
      setSuggestions([])
      return
    }
    let active = true
    const timer = setTimeout(() => {
      api
        .searchFoods({ q, page: 1, page_size: 6 })
        .then((res) => {
          if (active) setSuggestions((res.foods || []).map(normalizeFood))
        })
        .catch(() => {
          if (active) setSuggestions([])
        })
    }, 150)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [searchQuery])

  const openFoodDetails = async (food) => {
    const initialMeta = getFoodUnitMeta(food)
    setSelectedFood(food)
    setUnitMode('unit')
    setSelectedServingIdx('0')
    setQuantityInput(String(initialMeta.referenceQuantity))
    setCalculatedResult(null)
    setIsCalculating(true)
    try {
      const detail = normalizeFood(await api.getFoodById(food.food_id))
      const meta = getFoodUnitMeta(detail)
      setSelectedFood(detail)
      setQuantityInput(String(meta.referenceQuantity))
      const calc = await api.calculateFoodNutrition({
        food_id: detail.food_id,
        unit_quantity: meta.referenceQuantity,
      })
      setCalculatedResult(calc)
    } catch (err) {
      toast.error(err.message || 'Unable to load food nutrition calculation.')
    } finally {
      setIsCalculating(false)
    }
  }

  const runModalCalculation = async (overrideGrams = null) => {
    if (!selectedFood) return

    let payload
    if (overrideGrams !== null) {
      payload = { food_id: selectedFood.food_id, quantity_grams: overrideGrams }
    } else if (unitMode === 'unit') {
      const qty = Number(quantityInput)
      if (!qty || qty <= 0) {
        toast.error('Please enter a valid quantity greater than 0.')
        return
      }
      payload = { food_id: selectedFood.food_id, unit_quantity: qty }
    } else if (unitMode === 'grams') {
      const g = Number(quantityInput)
      if (!g || g <= 0 || g > 5000) {
        toast.error('Please enter a valid quantity between 1 g and 5,000 g.')
        return
      }
      payload = { food_id: selectedFood.food_id, quantity_grams: g }
    } else {
      const qty = Number(quantityInput)
      const opt = selectedFood.serving_options?.[Number(selectedServingIdx)]
      if (!qty || qty <= 0 || !opt) {
        toast.error('Please enter a valid serving count greater than 0.')
        return
      }
      payload = {
        food_id: selectedFood.food_id,
        servings: qty,
        serving_grams: opt.grams,
      }
    }

    setIsCalculating(true)
    try {
      const res = await api.calculateFoodNutrition(payload)
      setCalculatedResult(res)
    } catch (err) {
      toast.error(err.message || 'Quantity calculation failed.')
    } finally {
      setIsCalculating(false)
    }
  }

  const handleToggleFavorite = async (food) => {
    try {
      if (food.is_favorite) {
        await api.removeFavoriteFood(food.food_id)
        toast.info(`Removed ${food.name} from favourites.`)
      } else {
        await api.addFavoriteFood(food.food_id)
        toast.success(`Added ${food.name} to favourites!`)
      }
      setFoods((prev) =>
        prev
          .map((item) =>
            item.food_id === food.food_id ? { ...item, is_favorite: !food.is_favorite } : item
          )
          .filter((item) => (activeCategory === 'Favourites' ? item.is_favorite : true))
      )
      if (selectedFood?.food_id === food.food_id) {
        setSelectedFood((prev) => (prev ? { ...prev, is_favorite: !food.is_favorite } : prev))
      }
    } catch (err) {
      toast.error(err.message || 'Unable to update favourite.')
    }
  }

  const handleAddToDiary = async (
    food,
    mealName,
    unitQty = null,
    gramsOverride = null,
    unitNameOverride = null
  ) => {
    const meta = getFoodUnitMeta(food)
    const resolvedUnitQty = unitQty ?? meta.referenceQuantity
    const resolvedUnitName = unitNameOverride ?? meta.servingUnit
    const resolvedGrams = gramsOverride ?? food.default_serving_size ?? 100
    const displayLabel = formatUnitDisplay(resolvedUnitQty, resolvedUnitName, resolvedGrams)
    try {
      await addFoodToMeal(mealName, {
        food_id: food.food_id,
        name: food.name,
        quantity: displayLabel,
        quantity_grams: resolvedGrams,
        unit_quantity: resolvedUnitQty,
        unit_name: resolvedUnitName,
        calories: food.calories,
        protein: food.protein,
        carbs: food.carbs,
        fat: food.fat,
        fiber: food.fiber ?? 0,
        source: 'manual_search',
      })
      toast.success(`Added ${food.name} (${displayLabel}) to ${mealName}`)
    } catch (err) {
      toast.error(err.message || 'Unable to add food to diary.')
    }
  }

  const handleAddCalculatedToDiary = async () => {
    if (!selectedFood || !calculatedResult) return
    const meta = getFoodUnitMeta(selectedFood)
    const unitQty = calculatedResult.unit_quantity ?? meta.referenceQuantity
    const unitName = calculatedResult.serving_unit ?? meta.servingUnit
    const displayLabel = formatUnitDisplay(unitQty, unitName, calculatedResult.quantity_grams)
    const multiplier = Number(
      (calculatedResult.quantity_grams / selectedFood.default_serving_size).toFixed(2)
    )
    try {
      await addFoodToMeal(modalMeal, {
        food_id: selectedFood.food_id,
        name: selectedFood.name,
        quantity: displayLabel,
        quantity_grams: calculatedResult.quantity_grams,
        unit_quantity: unitQty,
        unit_name: unitName,
        quantityMultiplier: multiplier > 0 ? multiplier : 1,
        calories: calculatedResult.calories,
        protein: calculatedResult.protein,
        carbs: calculatedResult.carbohydrates,
        fat: calculatedResult.fat,
        fiber: calculatedResult.fiber,
        source: 'manual_search',
      })
      toast.success(
        `Added ${selectedFood.name} (${displayLabel}) to ${modalMeal}`
      )
      setSelectedFood(null)
    } catch (err) {
      toast.error(err.message || 'Unable to log calculated portion.')
    }
  }

  return (
    <div className="space-y-6">
      {/* Search Bar with Suggestions & Clear */}
      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs sm:flex-row sm:items-center">
        <div className="relative w-full sm:max-w-md">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <Input
            placeholder="Search Indian & global foods (e.g., Idli, Dosa, Rice, Egg, Chicken)..."
            value={searchQuery}
            onFocus={() => setShowSuggestions(true)}
            onBlur={() => setTimeout(() => setShowSuggestions(false), 180)}
            onChange={(e) => {
              setSearchQuery(e.target.value)
              setPage(1)
              setShowSuggestions(true)
            }}
            className="pl-10 pr-9"
          />
          {searchQuery && (
            <button
              type="button"
              onClick={() => {
                setSearchQuery('')
                setPage(1)
                setSuggestions([])
              }}
              aria-label="Clear search"
              className="absolute right-3 top-1/2 -translate-y-1/2 rounded p-0.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 cursor-pointer"
            >
              <X className="h-4 w-4" />
            </button>
          )}

          {showSuggestions && suggestions.length > 0 && (
            <div className="absolute left-0 right-0 top-full z-30 mt-1.5 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-lg">
              {suggestions.map((item) => (
                <button
                  key={item.food_id}
                  type="button"
                  onMouseDown={() => {
                    setSearchQuery(item.name)
                    setShowSuggestions(false)
                    openFoodDetails(item)
                  }}
                  className="flex w-full items-center justify-between px-3.5 py-2.5 text-left text-sm hover:bg-emerald-50 cursor-pointer"
                >
                  <div>
                    <span className="font-medium text-slate-900">{item.name}</span>
                    <span className="ml-2 text-xs text-slate-400">{item.category}</span>
                  </div>
                  <span className="text-xs font-semibold text-emerald-700 tabular-nums">
                    {item.calories_per_100g} kcal/100g
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="flex items-center gap-2 text-sm text-slate-500">
          {isLoading && <Loader2 className="h-4 w-4 animate-spin text-emerald-600" />}
          <span>Showing</span>
          <Badge variant="soft" className="tabular-nums">
            {foods.length} of {total} items
          </Badge>
        </div>
      </div>

      {/* Category Tabs */}
      <div className="flex flex-wrap gap-2">
        {CATEGORY_TABS.map((category) => {
          const active = activeCategory === category
          return (
            <button
              key={category}
              type="button"
              onClick={() => {
                setActiveCategory(category)
                setPage(1)
              }}
              className={`inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-xs font-medium transition-all cursor-pointer ${
                active
                  ? 'border-emerald-600 bg-emerald-600 text-white shadow-2xs'
                  : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50'
              }`}
            >
              {category === 'Favourites' && (
                <Heart className={`h-3.5 w-3.5 ${active ? 'fill-white' : 'text-red-500'}`} />
              )}
              {category}
            </button>
          )
        })}
      </div>

      {/* Food Cards Grid */}
      {isLoading && foods.length === 0 ? (
        <div className="flex min-h-60 flex-col items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white p-10">
          <Loader2 className="h-7 w-7 animate-spin text-emerald-600" />
          <p className="text-sm text-slate-500">Searching PostgreSQL food database...</p>
        </div>
      ) : foods.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-200 bg-white p-12 text-center">
          <p className="font-display text-base font-semibold text-slate-800">
            No matching food items found
          </p>
          <p className="mt-1 text-sm text-slate-500">
            {activeCategory === 'Favourites'
              ? 'Mark any food card with the heart icon to save it to your private favourites.'
              : 'Try clearing your search term or selecting "All" categories.'}
          </p>
        </div>
      ) : (
        <>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {foods.map((food) => (
              <FoodCard
                key={food.id}
                food={food}
                onAddToDiary={handleAddToDiary}
                onToggleFavorite={handleToggleFavorite}
                onViewDetails={openFoodDetails}
              />
            ))}
          </div>

          {totalPages > 1 && (
            <div className="flex items-center justify-between rounded-2xl border border-slate-200/80 bg-white px-5 py-3">
              <p className="text-xs text-slate-500 tabular-nums">
                Page {page} of {totalPages}
              </p>
              <div className="flex items-center gap-2">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  <ChevronLeft className="h-4 w-4" />
                  Previous
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                >
                  Next
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            </div>
          )}
        </>
      )}

      {/* Food Details & Quantity Calculator Modal */}
      <Dialog
        open={Boolean(selectedFood)}
        onOpenChange={(open) => {
          if (!open) setSelectedFood(null)
        }}
      >
        <DialogContent
          className="max-w-xl max-h-[90vh] overflow-y-auto"
          onClose={() => setSelectedFood(null)}
        >
          {selectedFood && (
            <>
              <DialogHeader>
                <div className="flex flex-wrap items-center gap-2 pr-6">
                  <DialogTitle>{selectedFood.name}</DialogTitle>
                  <Badge variant="soft">{selectedFood.category}</Badge>
                  <Badge variant="outline">
                    {selectedFood.is_vegetarian ? 'Vegetarian' : 'Non-Vegetarian'}
                  </Badge>
                </div>
                <DialogDescription>
                  {selectedFood.preparation_method || 'Approximate nutrition per 100 g'} • Default
                  serving: {selectedFood.default_serving_unit}
                </DialogDescription>
              </DialogHeader>

              <div className="space-y-5">
                {/* Per 100g Baseline */}
                <div className="rounded-xl border border-slate-100 bg-slate-50/70 p-3.5">
                  <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Reference Values per 100 g
                  </p>
                  <div className="grid grid-cols-5 gap-2 text-center text-xs">
                    <div>
                      <p className="text-slate-500">Calories</p>
                      <p className="font-bold text-slate-900 tabular-nums">
                        {selectedFood.calories_per_100g}
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-500">Protein</p>
                      <p className="font-bold text-emerald-700 tabular-nums">
                        {selectedFood.protein_per_100g}g
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-500">Carbs</p>
                      <p className="font-bold text-slate-900 tabular-nums">
                        {selectedFood.carbs_per_100g}g
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-500">Fat</p>
                      <p className="font-bold text-slate-900 tabular-nums">
                        {selectedFood.fat_per_100g}g
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-500">Fiber</p>
                      <p className="font-bold text-slate-900 tabular-nums">
                        {selectedFood.fiber_per_100g}g
                      </p>
                    </div>
                  </div>
                </div>

                {/* Quantity Calculator */}
                <div className="space-y-3 rounded-xl border border-slate-200 p-4">
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
                      <Calculator className="h-4 w-4 text-emerald-600" />
                      Quantity Nutrition Calculator
                    </span>
                    <button
                      type="button"
                      onClick={() => handleToggleFavorite(selectedFood)}
                      className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-red-600 cursor-pointer"
                    >
                      <Heart
                        className={`h-3.5 w-3.5 ${
                          selectedFood.is_favorite ? 'fill-red-500 text-red-500' : 'text-slate-400'
                        }`}
                      />
                      {selectedFood.is_favorite ? 'Saved in Favourites' : 'Save Favourite'}
                    </button>
                  </div>

                  {/* Defined Serving Options Quick Buttons */}
                  <div className="flex flex-wrap gap-1.5">
                    {selectedFood.serving_options?.map((opt, idx) => (
                      <button
                        key={`${opt.label}-${idx}`}
                        type="button"
                        onClick={() => {
                          setUnitMode('grams')
                          setQuantityInput(String(opt.grams))
                          runModalCalculation(opt.grams)
                        }}
                        className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 hover:border-emerald-300 hover:bg-emerald-50 cursor-pointer"
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>

                  <div className="grid gap-3 sm:grid-cols-12">
                    <div className="space-y-1 sm:col-span-3">
                      <Label htmlFor="calc-qty-input">Quantity</Label>
                      <Input
                        id="calc-qty-input"
                        type="number"
                        min="0.25"
                        step={
                          unitMode === 'grams'
                            ? '10'
                            : getFoodUnitMeta(selectedFood).unitType === 'count' ||
                                unitMode === 'serving'
                              ? '0.5'
                              : '5'
                        }
                        value={quantityInput}
                        onChange={(e) => setQuantityInput(e.target.value)}
                      />
                    </div>

                    <div className="space-y-1 sm:col-span-6">
                      <Label htmlFor="calc-unit-select">Serving Unit</Label>
                      <Select
                        id="calc-unit-select"
                        value={
                          unitMode === 'unit'
                            ? 'unit'
                            : unitMode === 'grams'
                              ? 'grams'
                              : selectedServingIdx
                        }
                        onChange={(e) => {
                          const meta = getFoodUnitMeta(selectedFood)
                          if (e.target.value === 'unit') {
                            setUnitMode('unit')
                            setQuantityInput(String(meta.referenceQuantity))
                          } else if (e.target.value === 'grams') {
                            setUnitMode('grams')
                            setQuantityInput(String(selectedFood.default_serving_size))
                          } else {
                            setUnitMode('serving')
                            setSelectedServingIdx(e.target.value)
                            setQuantityInput('1')
                          }
                        }}
                      >
                        <option value="unit">
                          {getFoodUnitMeta(selectedFood).servingUnit} (default)
                        </option>
                        <option value="grams">Grams (g)</option>
                        {selectedFood.serving_options?.map((opt, idx) => (
                          <option key={`${opt.label}-${idx}`} value={String(idx)}>
                            {opt.label}
                          </option>
                        ))}
                      </Select>
                    </div>

                    <div className="flex items-end sm:col-span-3">
                      <Button
                        type="button"
                        className="w-full"
                        onClick={() => runModalCalculation(null)}
                        disabled={isCalculating}
                      >
                        {isCalculating ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          'Calculate'
                        )}
                      </Button>
                    </div>
                  </div>
                </div>

                {/* Calculated Total Nutrition Results */}
                {calculatedResult && (
                  <div className="space-y-3 rounded-xl border border-emerald-200 bg-emerald-50/50 p-4">
                    <div className="flex items-center justify-between">
                      <p className="text-sm font-semibold text-emerald-950">
                        Total for{' '}
                        {formatUnitDisplay(
                          calculatedResult.unit_quantity,
                          calculatedResult.serving_unit,
                          calculatedResult.quantity_grams
                        )}{' '}
                        ({formatNumberCompact(calculatedResult.quantity_grams)} g)
                      </p>
                      <Badge variant="soft">
                        {Math.round((calculatedResult.calories / targets.dailyCalories) * 100)}% of
                        daily calorie target
                      </Badge>
                    </div>

                    <div className="grid grid-cols-5 gap-2 text-center">
                      <div className="rounded-lg bg-white p-2.5 shadow-2xs">
                        <p className="text-[11px] text-slate-500">Calories</p>
                        <p className="font-display text-base font-bold text-slate-900 tabular-nums">
                          {calculatedResult.calories}
                        </p>
                        <p className="text-[10px] text-slate-400">kcal</p>
                      </div>
                      <div className="rounded-lg bg-white p-2.5 shadow-2xs">
                        <p className="text-[11px] text-slate-500">Protein</p>
                        <p className="font-display text-base font-bold text-emerald-700 tabular-nums">
                          {calculatedResult.protein}g
                        </p>
                        <p className="text-[10px] text-slate-400">
                          {Math.round((calculatedResult.protein / targets.protein) * 100)}% goal
                        </p>
                      </div>
                      <div className="rounded-lg bg-white p-2.5 shadow-2xs">
                        <p className="text-[11px] text-slate-500">Carbs</p>
                        <p className="font-display text-base font-bold text-slate-900 tabular-nums">
                          {calculatedResult.carbohydrates}g
                        </p>
                        <p className="text-[10px] text-slate-400">
                          {Math.round((calculatedResult.carbohydrates / targets.carbs) * 100)}% goal
                        </p>
                      </div>
                      <div className="rounded-lg bg-white p-2.5 shadow-2xs">
                        <p className="text-[11px] text-slate-500">Fat</p>
                        <p className="font-display text-base font-bold text-slate-900 tabular-nums">
                          {calculatedResult.fat}g
                        </p>
                        <p className="text-[10px] text-slate-400">
                          {Math.round((calculatedResult.fat / targets.fat) * 100)}% goal
                        </p>
                      </div>
                      <div className="rounded-lg bg-white p-2.5 shadow-2xs">
                        <p className="text-[11px] text-slate-500">Fiber</p>
                        <p className="font-display text-base font-bold text-slate-900 tabular-nums">
                          {calculatedResult.fiber}g
                        </p>
                        <p className="text-[10px] text-slate-400">
                          {Math.round((calculatedResult.fiber / targets.fiber) * 100)}% goal
                        </p>
                      </div>
                    </div>

                    <p className="flex items-start gap-1.5 text-[11px] text-slate-600">
                      <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                      {calculatedResult.note}
                    </p>
                  </div>
                )}
              </div>

              <DialogFooter className="mt-5 flex-wrap justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Select
                    aria-label="Meal section for calculated food"
                    value={modalMeal}
                    onChange={(e) => setModalMeal(e.target.value)}
                    className="h-9 text-xs"
                  >
                    {MEAL_SECTIONS.map((m) => (
                      <option key={m} value={m}>
                        {m}
                      </option>
                    ))}
                  </Select>
                  <Button
                    type="button"
                    size="sm"
                    onClick={handleAddCalculatedToDiary}
                    disabled={!calculatedResult}
                  >
                    <Plus className="h-4 w-4" />
                    Add to Diary
                  </Button>
                </div>

                <Button type="button" variant="outline" onClick={() => setSelectedFood(null)}>
                  Close
                </Button>
              </DialogFooter>
            </>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}
