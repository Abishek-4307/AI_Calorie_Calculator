import React, { useMemo, useState } from 'react'
import { Eye, Heart, Plus } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select } from '@/components/ui/select'
import { MEAL_SECTIONS } from '@/context/AppContext'
import {
  computeGramsFromUnit,
  computeScaledNutrition,
  getReferenceServingSummary,
} from '@/utils/foodUnits'

export function FoodCard({ food, onAddToDiary, onToggleFavorite, onViewDetails }) {
  const [selectedMeal, setSelectedMeal] = useState('Lunch')
  const refSummary = useMemo(() => getReferenceServingSummary(food), [food])
  const [unitQtyInput, setUnitQtyInput] = useState(() => String(refSummary.referenceQuantity))
  const [isAdding, setIsAdding] = useState(false)

  const currentQty = Number(unitQtyInput) > 0 ? Number(unitQtyInput) : refSummary.referenceQuantity
  const currentGrams = useMemo(() => computeGramsFromUnit(food, currentQty), [food, currentQty])
  const liveMacros = useMemo(
    () => computeScaledNutrition(food, currentGrams) || refSummary,
    [currentGrams, food, refSummary]
  )

  const handleQuickAdd = async () => {
    if (isAdding) return
    setIsAdding(true)
    try {
      await onAddToDiary(food, selectedMeal, currentQty, currentGrams, refSummary.servingUnit)
    } finally {
      setIsAdding(false)
    }
  }

  return (
    <Card className="group flex flex-col overflow-hidden hover:border-emerald-200 hover:shadow-md">
      <div
        role="button"
        tabIndex={0}
        onClick={() => onViewDetails?.(food)}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            onViewDetails?.(food)
          }
        }}
        className="relative h-36 w-full cursor-pointer overflow-hidden bg-slate-50"
      >
        <img
          src={food.image}
          alt={food.name}
          className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
        />
        <Badge
          variant="outline"
          className="absolute left-3 top-3 border-slate-200/80 bg-white/95 text-slate-700 shadow-2xs"
        >
          {food.category}
        </Badge>

        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation()
            onToggleFavorite?.(food)
          }}
          aria-label={food.is_favorite ? `Remove ${food.name} from favourites` : `Add ${food.name} to favourites`}
          className="absolute right-3 top-3 flex h-8 w-8 items-center justify-center rounded-full border border-slate-200/80 bg-white/95 shadow-2xs transition-colors hover:bg-red-50 cursor-pointer"
        >
          <Heart
            className={`h-4 w-4 ${
              food.is_favorite ? 'fill-red-500 text-red-500' : 'text-slate-400'
            }`}
          />
        </button>
      </div>

      <CardContent className="flex flex-1 flex-col justify-between p-4">
        <div>
          <div className="flex items-start justify-between gap-2">
            <div className="min-w-0">
              <h3 className="font-display text-base font-semibold text-slate-900 leading-snug">
                {food.name}
              </h3>
              <p className="mt-0.5 text-[11px] text-slate-500">
                Unit: <span className="font-medium text-slate-700">{refSummary.servingUnit}</span> •{' '}
                {food.default_serving_unit || food.serving} •{' '}
                <span className={food.is_vegetarian ? 'text-emerald-700' : 'text-amber-700'}>
                  {food.is_vegetarian ? 'Veg' : 'Non-Veg'}
                </span>
              </p>
            </div>
            <span className="shrink-0 rounded-lg bg-emerald-50 px-2 py-1 text-xs font-bold text-emerald-700 tabular-nums">
              {liveMacros.calories} kcal
            </span>
          </div>

          <div className="mt-3 grid grid-cols-4 gap-1.5 rounded-xl bg-slate-50 p-2 text-center">
            <div>
              <p className="text-[10px] text-slate-500">Protein</p>
              <p className="text-xs font-semibold text-slate-900 tabular-nums">
                {liveMacros.protein}g
              </p>
            </div>
            <div className="border-x border-slate-200">
              <p className="text-[10px] text-slate-500">Carbs</p>
              <p className="text-xs font-semibold text-slate-900 tabular-nums">
                {liveMacros.carbs}g
              </p>
            </div>
            <div className="border-r border-slate-200">
              <p className="text-[10px] text-slate-500">Fat</p>
              <p className="text-xs font-semibold text-slate-900 tabular-nums">
                {liveMacros.fat}g
              </p>
            </div>
            <div>
              <p className="text-[10px] text-slate-500">Fiber</p>
              <p className="text-xs font-semibold text-slate-900 tabular-nums">
                {liveMacros.fiber}g
              </p>
            </div>
          </div>
        </div>

        <div className="mt-4 space-y-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="h-8 w-full text-xs"
            onClick={() => onViewDetails?.(food)}
          >
            <Eye className="h-3.5 w-3.5 text-emerald-600" />
            View Details &amp; Calculator
          </Button>

          <div className="flex items-center gap-1.5">
            <div className="flex w-24 shrink-0 items-center rounded-lg border border-slate-200 bg-white pr-1.5">
              <Input
                type="number"
                aria-label={`Quantity for ${food.name}`}
                min={refSummary.unitType === 'count' ? '0.25' : '1'}
                step={refSummary.unitType === 'count' ? '0.5' : '10'}
                value={unitQtyInput}
                onChange={(e) => setUnitQtyInput(e.target.value)}
                className="h-9 border-0 px-2 text-xs shadow-none focus-visible:ring-0"
              />
              <span className="text-[10px] font-medium text-slate-500">
                {refSummary.servingUnit === 'grams' ? 'g' : refSummary.servingUnit}
              </span>
            </div>

            <Select
              aria-label={`Select meal for ${food.name}`}
              value={selectedMeal}
              onChange={(e) => setSelectedMeal(e.target.value)}
              className="h-9 text-xs"
            >
              {MEAL_SECTIONS.map((meal) => (
                <option key={meal} value={meal}>
                  {meal}
                </option>
              ))}
            </Select>

            <Button
              size="sm"
              className="h-9 shrink-0"
              disabled={isAdding}
              onClick={handleQuickAdd}
            >
              <Plus className="h-3.5 w-3.5" />
              {isAdding ? '...' : 'Add'}
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
