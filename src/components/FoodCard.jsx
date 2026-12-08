import React, { useState } from 'react'
import { Plus } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Select } from '@/components/ui/select'
import { MEAL_SECTIONS } from '@/context/AppContext'

export function FoodCard({ food, onAddToDiary }) {
  const [selectedMeal, setSelectedMeal] = useState('Lunch')

  return (
    <Card className="group flex flex-col overflow-hidden hover:border-emerald-200 hover:shadow-md">
      <div className="relative h-40 w-full overflow-hidden bg-slate-50">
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
      </div>

      <CardContent className="flex flex-1 flex-col justify-between p-4">
        <div>
          <div className="flex items-start justify-between gap-2">
            <h3 className="font-display text-base font-semibold text-slate-900 leading-snug">
              {food.name}
            </h3>
            <span className="shrink-0 rounded-lg bg-emerald-50 px-2 py-1 text-xs font-bold text-emerald-700 tabular-nums">
              {food.calories} kcal
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-500">Serving: {food.serving}</p>

          <div className="mt-3 grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-2.5 text-center">
            <div>
              <p className="text-[11px] text-slate-500">Protein</p>
              <p className="text-xs font-semibold text-slate-900 tabular-nums">{food.protein}g</p>
            </div>
            <div className="border-x border-slate-200">
              <p className="text-[11px] text-slate-500">Carbs</p>
              <p className="text-xs font-semibold text-slate-900 tabular-nums">{food.carbs}g</p>
            </div>
            <div>
              <p className="text-[11px] text-slate-500">Fat</p>
              <p className="text-xs font-semibold text-slate-900 tabular-nums">{food.fat}g</p>
            </div>
          </div>
        </div>

        <div className="mt-4 flex items-center gap-2">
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
            onClick={() => onAddToDiary(food, selectedMeal)}
          >
            <Plus className="h-3.5 w-3.5" />
            Add to Diary
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}

