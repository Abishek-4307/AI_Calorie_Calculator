import React, { useState } from 'react'
import { Pencil, Plus, Trash2 } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { AddFoodModal } from '@/components/AddFoodModal'
import { MEAL_SECTIONS, useApp } from '@/context/AppContext'
import { toast } from 'sonner'

export default function FoodDiary() {
  const { meals, totals, targets, updateFoodInMeal, removeFoodFromMeal } = useApp()

  const [addModalOpen, setAddModalOpen] = useState(false)
  const [addMealTarget, setAddMealTarget] = useState('Breakfast')

  const [editingEntry, setEditingEntry] = useState(null)

  const handleOpenAdd = (mealName) => {
    setAddMealTarget(mealName)
    setAddModalOpen(true)
  }

  const handleSaveEdit = (e) => {
    e.preventDefault()
    if (!editingEntry) return
    if (!editingEntry.name.trim() || !editingEntry.quantity.trim()) {
      toast.error('Food name and quantity are required.')
      return
    }
    updateFoodInMeal(editingEntry.mealName, editingEntry.id, {
      name: editingEntry.name.trim(),
      quantity: editingEntry.quantity.trim(),
      calories: editingEntry.calories,
      protein: editingEntry.protein,
      carbs: editingEntry.carbs,
      fat: editingEntry.fat,
    })
    toast.success(`Updated "${editingEntry.name}"`)
    setEditingEntry(null)
  }

  const handleDelete = (mealName, item) => {
    removeFoodFromMeal(mealName, item.id)
    toast.success(`Removed "${item.name}" from ${mealName}`)
  }

  return (
    <div className="space-y-6">
      {/* Daily Totals Banner */}
      <Card>
        <CardContent className="grid gap-4 p-5 sm:grid-cols-4">
          <div>
            <p className="text-xs font-medium text-slate-500">Total Calories</p>
            <p className="mt-1 font-display text-2xl font-bold text-slate-900 tabular-nums">
              {totals.calories}{' '}
              <span className="text-xs font-normal text-slate-500">
                / {targets.dailyCalories} kcal
              </span>
            </p>
          </div>
          <div>
            <p className="text-xs font-medium text-slate-500">Protein</p>
            <p className="mt-1 font-display text-2xl font-bold text-emerald-700 tabular-nums">
              {totals.protein}g{' '}
              <span className="text-xs font-normal text-slate-500">/ {targets.protein}g</span>
            </p>
          </div>
          <div>
            <p className="text-xs font-medium text-slate-500">Carbohydrates</p>
            <p className="mt-1 font-display text-2xl font-bold text-slate-900 tabular-nums">
              {totals.carbs}g{' '}
              <span className="text-xs font-normal text-slate-500">/ {targets.carbs}g</span>
            </p>
          </div>
          <div>
            <p className="text-xs font-medium text-slate-500">Fat</p>
            <p className="mt-1 font-display text-2xl font-bold text-slate-900 tabular-nums">
              {totals.fat}g{' '}
              <span className="text-xs font-normal text-slate-500">/ {targets.fat}g</span>
            </p>
          </div>
        </CardContent>
      </Card>

      {/* Meal Sections */}
      <div className="space-y-5">
        {MEAL_SECTIONS.map((mealName) => {
          const items = meals[mealName] || []
          const sectionCalories = items.reduce((sum, i) => sum + i.calories, 0)

          return (
            <Card key={mealName}>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 border-b border-slate-100 pb-4">
                <div>
                  <div className="flex items-center gap-2.5">
                    <CardTitle>{mealName}</CardTitle>
                    <Badge variant="soft" className="tabular-nums">
                      {sectionCalories} kcal
                    </Badge>
                  </div>
                  <CardDescription className="mt-1">
                    {items.length} {items.length === 1 ? 'logged item' : 'logged items'}
                  </CardDescription>
                </div>

                <Button size="sm" onClick={() => handleOpenAdd(mealName)}>
                  <Plus className="h-4 w-4" />
                  Add Food
                </Button>
              </CardHeader>

              <CardContent className="p-0">
                {items.length === 0 ? (
                  <div className="p-8 text-center text-sm text-slate-400">
                    Nothing logged for {mealName.toLowerCase()}. Click &ldquo;Add Food&rdquo; to
                    add a meal.
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold uppercase tracking-wider text-slate-500">
                        <tr>
                          <th className="px-5 py-3">Food Name</th>
                          <th className="px-4 py-3">Serving Quantity</th>
                          <th className="px-4 py-3 text-right">Calories</th>
                          <th className="px-4 py-3 text-right">Protein</th>
                          <th className="px-4 py-3 text-right">Carbs</th>
                          <th className="px-4 py-3 text-right">Fat</th>
                          <th className="px-5 py-3 text-right">Actions</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {items.map((item) => (
                          <tr key={item.id} className="transition-colors hover:bg-slate-50/70">
                            <td className="px-5 py-3.5 font-medium text-slate-900">{item.name}</td>
                            <td className="px-4 py-3.5 text-slate-500">{item.quantity}</td>
                            <td className="px-4 py-3.5 text-right font-semibold text-slate-900 tabular-nums">
                              {item.calories} kcal
                            </td>
                            <td className="px-4 py-3.5 text-right text-emerald-700 font-medium tabular-nums">
                              {item.protein}g
                            </td>
                            <td className="px-4 py-3.5 text-right text-slate-700 tabular-nums">
                              {item.carbs}g
                            </td>
                            <td className="px-4 py-3.5 text-right text-slate-700 tabular-nums">
                              {item.fat}g
                            </td>
                            <td className="px-5 py-3.5 text-right">
                              <div className="inline-flex items-center gap-1">
                                <Button
                                  type="button"
                                  size="icon"
                                  variant="ghost"
                                  aria-label={`Edit ${item.name}`}
                                  onClick={() => setEditingEntry({ ...item, mealName })}
                                >
                                  <Pencil className="h-4 w-4 text-slate-500" />
                                </Button>
                                <Button
                                  type="button"
                                  size="icon"
                                  variant="ghost"
                                  aria-label={`Delete ${item.name}`}
                                  onClick={() => handleDelete(mealName, item)}
                                >
                                  <Trash2 className="h-4 w-4 text-red-500" />
                                </Button>
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          )
        })}
      </div>

      <AddFoodModal
        open={addModalOpen}
        onOpenChange={setAddModalOpen}
        defaultMeal={addMealTarget}
      />

      {/* Edit Food Dialog */}
      <Dialog open={Boolean(editingEntry)} onOpenChange={(open) => !open && setEditingEntry(null)}>
        <DialogContent onClose={() => setEditingEntry(null)}>
          <DialogHeader>
            <DialogTitle>Edit Diary Entry</DialogTitle>
            <DialogDescription>Update serving details or nutritional values.</DialogDescription>
          </DialogHeader>

          {editingEntry && (
            <form onSubmit={handleSaveEdit} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="edit-food-name">Food Name</Label>
                <Input
                  id="edit-food-name"
                  value={editingEntry.name}
                  onChange={(e) => setEditingEntry({ ...editingEntry, name: e.target.value })}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="edit-food-qty">Serving Quantity</Label>
                <Input
                  id="edit-food-qty"
                  value={editingEntry.quantity}
                  onChange={(e) => setEditingEntry({ ...editingEntry, quantity: e.target.value })}
                />
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="space-y-1.5">
                  <Label htmlFor="edit-food-cal">Calories</Label>
                  <Input
                    id="edit-food-cal"
                    type="number"
                    min="0"
                    value={editingEntry.calories}
                    onChange={(e) =>
                      setEditingEntry({ ...editingEntry, calories: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="edit-food-pro">Protein (g)</Label>
                  <Input
                    id="edit-food-pro"
                    type="number"
                    min="0"
                    value={editingEntry.protein}
                    onChange={(e) =>
                      setEditingEntry({ ...editingEntry, protein: e.target.value })
                    }
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="edit-food-carb">Carbs (g)</Label>
                  <Input
                    id="edit-food-carb"
                    type="number"
                    min="0"
                    value={editingEntry.carbs}
                    onChange={(e) => setEditingEntry({ ...editingEntry, carbs: e.target.value })}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="edit-food-fat">Fat (g)</Label>
                  <Input
                    id="edit-food-fat"
                    type="number"
                    min="0"
                    value={editingEntry.fat}
                    onChange={(e) => setEditingEntry({ ...editingEntry, fat: e.target.value })}
                  />
                </div>
              </div>

              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setEditingEntry(null)}>
                  Cancel
                </Button>
                <Button type="submit">Save Changes</Button>
              </DialogFooter>
            </form>
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}

