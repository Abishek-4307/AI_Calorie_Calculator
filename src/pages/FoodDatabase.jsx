import React, { useMemo, useState } from 'react'
import { Search } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { FoodCard } from '@/components/FoodCard'
import { FOOD_CATEGORIES, SAMPLE_FOODS } from '@/data/sampleFoods'
import { useApp } from '@/context/AppContext'
import { toast } from 'sonner'

export default function FoodDatabase() {
  const { addFoodToMeal } = useApp()
  const [searchQuery, setSearchQuery] = useState('')
  const [activeCategory, setActiveCategory] = useState('All')

  const filteredFoods = useMemo(() => {
    return SAMPLE_FOODS.filter((food) => {
      const matchesCategory =
        activeCategory === 'All' || food.category === activeCategory
      const matchesSearch =
        food.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        food.category.toLowerCase().includes(searchQuery.toLowerCase())
      return matchesCategory && matchesSearch
    })
  }, [searchQuery, activeCategory])

  const handleAddToDiary = (food, mealName) => {
    addFoodToMeal(mealName, {
      name: food.name,
      quantity: food.serving,
      calories: food.calories,
      protein: food.protein,
      carbs: food.carbs,
      fat: food.fat,
    })
    toast.success(`Added ${food.name} to ${mealName}`)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs sm:flex-row sm:items-center">
        <div className="relative w-full sm:max-w-md">
          <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <Input
            placeholder="Search foods (e.g., Paneer, Chicken, Oats, Banana)..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10"
          />
        </div>

        <div className="flex items-center gap-2 text-sm text-slate-500">
          <span>Showing</span>
          <Badge variant="soft" className="tabular-nums">
            {filteredFoods.length} items
          </Badge>
        </div>
      </div>

      {/* Category Filters */}
      <div className="flex flex-wrap gap-2">
        {FOOD_CATEGORIES.map((category) => {
          const active = activeCategory === category
          return (
            <button
              key={category}
              type="button"
              onClick={() => setActiveCategory(category)}
              className={`rounded-full border px-3.5 py-1.5 text-xs font-medium transition-all cursor-pointer ${
                active
                  ? 'border-emerald-600 bg-emerald-600 text-white shadow-2xs'
                  : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50'
              }`}
            >
              {category}
            </button>
          )
        })}
      </div>

      {/* Food Cards Grid */}
      {filteredFoods.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-200 bg-white p-12 text-center">
          <p className="font-display text-base font-semibold text-slate-800">
            No matching food items found
          </p>
          <p className="mt-1 text-sm text-slate-500">
            Try clearing your search term or selecting &ldquo;All&rdquo; categories.
          </p>
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {filteredFoods.map((food) => (
            <FoodCard key={food.id} food={food} onAddToDiary={handleAddToDiary} />
          ))}
        </div>
      )}
    </div>
  )
}

