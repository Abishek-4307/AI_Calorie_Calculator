import React, { useMemo, useState } from 'react'
import {
  AlertTriangle,
  Calendar,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Flame,
  Loader2,
  Pencil,
  PieChart as PieChartIcon,
  Plus,
  Trash2,
  Utensils,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { Select } from '@/components/ui/select'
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

const MACRO_COLORS = ['#059669', '#d97706', '#0284c7']

function shiftIsoDate(dateStr, deltaDays) {
  const [y, m, d] = dateStr.split('-').map(Number)
  const dt = new Date(Date.UTC(y, m - 1, d + deltaDays))
  return dt.toISOString().slice(0, 10)
}

function sourceBadgeLabel(source) {
  if (source === 'ai_food_scanner') return 'AI Scan'
  if (source === 'custom_food_entry') return 'Custom'
  return 'Manual'
}

export default function FoodDiary() {
  const {
    meals,
    totals,
    targets,
    selectedDiaryDate,
    changeDiaryDate,
    diarySummary,
    diaryLoading,
    updateFoodInMeal,
    removeFoodFromMeal,
  } = useApp()

  const [todayStr] = useState(() => new Date().toISOString().slice(0, 10))
  const [addModalOpen, setAddModalOpen] = useState(false)
  const [addMealTarget, setAddMealTarget] = useState('Breakfast')
  const [editingEntry, setEditingEntry] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [isUpdating, setIsUpdating] = useState(false)
  const [isDeleting, setIsDeleting] = useState(false)
  const [collapsedMeals, setCollapsedMeals] = useState({})

  const dailyTarget = diarySummary?.daily_calorie_target ?? targets.dailyCalories
  const caloriesConsumed = diarySummary?.calories_consumed ?? totals.calories
  const remainingCalories = diarySummary?.remaining_calories ?? Math.max(0, dailyTarget - caloriesConsumed)
  const excessCalories = diarySummary?.excess_calories ?? Math.max(0, caloriesConsumed - dailyTarget)
  const isOverTarget = diarySummary?.is_over_target ?? caloriesConsumed > dailyTarget
  const calProgressPct =
    diarySummary?.calorie_progress_percent ??
    (dailyTarget > 0 ? Math.round((caloriesConsumed / dailyTarget) * 1000) / 10 : 0)

  const nutrientRows = useMemo(() => {
    if (diarySummary?.protein) {
      return [
        { ...diarySummary.protein, color: 'bg-emerald-600' },
        { ...diarySummary.carbohydrates, color: 'bg-amber-500' },
        { ...diarySummary.fat, color: 'bg-sky-600' },
        { ...diarySummary.fiber, color: 'bg-purple-600' },
      ]
    }
    const buildRow = (name, targetVal, consumedVal, color) => {
      const rem = Math.max(0, Math.round((targetVal - consumedVal) * 10) / 10)
      const exc = Math.max(0, Math.round((consumedVal - targetVal) * 10) / 10)
      const pct = targetVal > 0 ? Math.round((consumedVal / targetVal) * 1000) / 10 : 0
      return {
        name,
        unit: 'g',
        target: targetVal,
        consumed: consumedVal,
        remaining: rem,
        excess: exc,
        is_over_target: consumedVal > targetVal,
        progress_percent: pct,
        color,
      }
    }
    return [
      buildRow('Protein', targets.protein, totals.protein, 'bg-emerald-600'),
      buildRow('Carbohydrates', targets.carbs, totals.carbs, 'bg-amber-500'),
      buildRow('Fat', targets.fat, totals.fat, 'bg-sky-600'),
      buildRow('Fiber', targets.fiber ?? 30, totals.fiber ?? 0, 'bg-purple-600'),
    ]
  }, [diarySummary, targets, totals])

  const macroChartData = useMemo(() => {
    const pCals = (totals.protein || 0) * 4
    const cCals = (totals.carbs || 0) * 4
    const fCals = (totals.fat || 0) * 9
    if (pCals + cCals + fCals <= 0) return []
    return [
      { name: 'Protein (4 kcal/g)', value: Math.round(pCals), grams: totals.protein },
      { name: 'Carbs (4 kcal/g)', value: Math.round(cCals), grams: totals.carbs },
      { name: 'Fat (9 kcal/g)', value: Math.round(fCals), grams: totals.fat },
    ]
  }, [totals])

  const mealChartData = useMemo(() => {
    return MEAL_SECTIONS.map((m) => {
      const items = meals[m] || []
      return {
        name: m === 'Evening Snacks' ? 'Snacks' : m,
        calories: Math.round(items.reduce((acc, i) => acc + (Number(i.calories) || 0), 0)),
      }
    })
  }, [meals])

  const calorieBarData = useMemo(
    () => [
      {
        label: 'Today',
        Target: dailyTarget,
        Consumed: Math.round(caloriesConsumed),
      },
    ],
    [caloriesConsumed, dailyTarget]
  )

  const handleOpenAdd = (mealName) => {
    setAddMealTarget(mealName)
    setAddModalOpen(true)
  }

  const toggleMealCollapsed = (mealName) => {
    setCollapsedMeals((prev) => ({ ...prev, [mealName]: !prev[mealName] }))
  }

  const handleSaveEdit = async (e) => {
    e.preventDefault()
    if (!editingEntry || isUpdating) return
    const unitQty = Number(editingEntry.unitQuantityInput)
    const unitName = editingEntry.unitName || 'grams'
    if (!Number.isFinite(unitQty) || unitQty <= 0 || unitQty > 5000) {
      toast.error(`Please enter a valid quantity in ${unitName} (greater than 0).`)
      return
    }

    setIsUpdating(true)
    try {
      const updatePayload = {
        meal_type: editingEntry.nextMeal,
        unit_quantity: unitQty,
        unit_name: unitName,
      }
      if (unitName === 'grams' || unitName === 'g') {
        updatePayload.quantity_grams = unitQty
      }
      await updateFoodInMeal(editingEntry.mealName, editingEntry.id, updatePayload)
      toast.success(`Updated "${editingEntry.name}" (${unitQty} ${unitName})`)
      setEditingEntry(null)
    } catch (err) {
      toast.error(err?.response?.data?.detail || err.message || 'Unable to update diary entry.')
    } finally {
      setIsUpdating(false)
    }
  }

  const handleConfirmDelete = async () => {
    if (!deleteTarget || isDeleting) return
    setIsDeleting(true)
    try {
      await removeFoodFromMeal(deleteTarget.mealName, deleteTarget.item.id)
      toast.success(`Removed "${deleteTarget.item.name}" from ${deleteTarget.mealName}`)
      setDeleteTarget(null)
    } catch (err) {
      toast.error(err?.response?.data?.detail || err.message || 'Unable to delete diary entry.')
    } finally {
      setIsDeleting(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Header & Date Selector */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Food Diary</h1>
          <p className="text-sm text-slate-500">
            Track daily meals, monitor calorie progress, and compare macros against your Phase 5 &amp; 6 targets.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-200 bg-white p-1.5 shadow-xs">
          <Button
            type="button"
            variant="ghost"
            size="icon"
            aria-label="Previous day"
            disabled={diaryLoading}
            onClick={() => changeDiaryDate(shiftIsoDate(selectedDiaryDate, -1))}
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <div className="flex items-center gap-1.5 px-1">
            <Calendar className="h-4 w-4 text-emerald-600" />
            <Input
              type="date"
              max={todayStr}
              value={selectedDiaryDate}
              onChange={(e) => e.target.value && changeDiaryDate(e.target.value)}
              className="h-8 w-36 border-0 bg-transparent p-0 text-sm font-medium focus-visible:ring-0"
            />
          </div>
          <Button
            type="button"
            variant="ghost"
            size="icon"
            aria-label="Next day"
            disabled={diaryLoading || selectedDiaryDate >= todayStr}
            onClick={() => changeDiaryDate(shiftIsoDate(selectedDiaryDate, 1))}
          >
            <ChevronRight className="h-4 w-4" />
          </Button>
          {selectedDiaryDate !== todayStr ? (
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => changeDiaryDate(todayStr)}
            >
              Today
            </Button>
          ) : null}
          {diaryLoading ? <Loader2 className="mr-1 h-4 w-4 animate-spin text-emerald-600" /> : null}
        </div>
      </div>

      {/* Daily Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardContent className="p-5">
            <p className="text-xs font-medium text-slate-500">Daily Calorie Target</p>
            <p className="mt-1 font-display text-2xl font-bold text-slate-900 tabular-nums">
              {dailyTarget.toLocaleString()} kcal
            </p>
            <p className="mt-1 text-[11px] text-slate-400">
              {diarySummary?.target_source || 'Phase 5 Calorie Target'}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <p className="text-xs font-medium text-slate-500">Calories Consumed</p>
            <p className="mt-1 font-display text-2xl font-bold text-emerald-700 tabular-nums">
              {Math.round(caloriesConsumed).toLocaleString()} kcal
            </p>
            <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                className={`h-full rounded-full transition-all ${
                  isOverTarget ? 'bg-rose-500' : 'bg-emerald-600'
                }`}
                style={{ width: `${Math.min(100, calProgressPct)}%` }}
              />
            </div>
          </CardContent>
        </Card>

        <Card className={isOverTarget ? 'border-rose-200 bg-rose-50/40' : ''}>
          <CardContent className="p-5">
            <p className="text-xs font-medium text-slate-500">
              {isOverTarget ? 'Calories Exceeded' : 'Calories Remaining'}
            </p>
            <p
              className={`mt-1 font-display text-2xl font-bold tabular-nums ${
                isOverTarget ? 'text-rose-700' : 'text-slate-900'
              }`}
            >
              {isOverTarget
                ? `+${Math.round(excessCalories).toLocaleString()} kcal`
                : `${Math.round(remainingCalories).toLocaleString()} kcal`}
            </p>
            <p className="mt-1 text-[11px] text-slate-500">
              {isOverTarget ? 'Over daily target' : `${calProgressPct}% of daily goal`}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="p-5">
            <p className="text-xs font-medium text-slate-500">Protein Consumed</p>
            <p className="mt-1 font-display text-2xl font-bold text-emerald-700 tabular-nums">
              {totals.protein} g{' '}
              <span className="text-xs font-normal text-slate-500">/ {targets.protein} g</span>
            </p>
            <p className="mt-1 text-[11px] text-slate-400">
              Fiber: {totals.fiber ?? 0} g / {targets.fiber ?? 30} g
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Macronutrient Target vs Consumed Table */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Macronutrient &amp; Fiber Progress</CardTitle>
          <CardDescription>
            Live comparison against your Phase 6 daily targets ({selectedDiaryDate}).
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 text-xs font-semibold uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-4">Nutrient</th>
                  <th className="py-2 px-3 text-right">Daily Target</th>
                  <th className="py-2 px-3 text-right">Consumed</th>
                  <th className="py-2 px-3 text-right">Remaining / Status</th>
                  <th className="py-2 pl-4 w-44">Progress</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {nutrientRows.map((row) => (
                  <tr key={row.name}>
                    <td className="py-2.5 pr-4 font-medium text-slate-900">{row.name}</td>
                    <td className="py-2.5 px-3 text-right text-slate-600 tabular-nums">
                      {row.target} {row.unit}
                    </td>
                    <td className="py-2.5 px-3 text-right font-semibold text-slate-900 tabular-nums">
                      {row.consumed} {row.unit}
                    </td>
                    <td className="py-2.5 px-3 text-right tabular-nums">
                      {row.is_over_target ? (
                        <span className="font-medium text-rose-600">+{row.excess} {row.unit} excess</span>
                      ) : (
                        <span className="text-emerald-700">{row.remaining} {row.unit} left</span>
                      )}
                    </td>
                    <td className="py-2.5 pl-4">
                      <div className="flex items-center gap-2">
                        <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                          <div
                            className={`h-full rounded-full ${row.is_over_target ? 'bg-rose-500' : row.color}`}
                            style={{ width: `${Math.min(100, row.progress_percent)}%` }}
                          />
                        </div>
                        <span className="w-10 text-right text-xs text-slate-500 tabular-nums">
                          {Math.round(row.progress_percent)}%
                        </span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Meal Sections */}
      <div className="space-y-4">
        {MEAL_SECTIONS.map((mealName) => {
          const items = meals[mealName] || []
          const sectionCalories = Math.round(
            items.reduce((sum, i) => sum + (Number(i.calories) || 0), 0)
          )
          const isCollapsed = Boolean(collapsedMeals[mealName])

          return (
            <Card key={mealName}>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 border-b border-slate-100 pb-4">
                <button
                  type="button"
                  onClick={() => toggleMealCollapsed(mealName)}
                  className="flex items-center gap-2.5 text-left"
                >
                  {isCollapsed ? (
                    <ChevronDown className="h-4 w-4 text-slate-500" />
                  ) : (
                    <ChevronUp className="h-4 w-4 text-slate-500" />
                  )}
                  <div>
                    <div className="flex items-center gap-2.5">
                      <CardTitle>{mealName === 'Evening Snacks' ? 'Snacks' : mealName}</CardTitle>
                      <Badge variant="soft" className="tabular-nums">
                        {sectionCalories} kcal
                      </Badge>
                    </div>
                    <CardDescription className="mt-0.5">
                      {items.length} {items.length === 1 ? 'logged item' : 'logged items'}
                    </CardDescription>
                  </div>
                </button>

                <Button size="sm" onClick={() => handleOpenAdd(mealName)}>
                  <Plus className="h-4 w-4" />
                  Add Food
                </Button>
              </CardHeader>

              {!isCollapsed ? (
                <CardContent className="p-0">
                  {items.length === 0 ? (
                    <div className="p-7 text-center text-sm text-slate-400">
                      Nothing logged for {mealName.toLowerCase()} on {selectedDiaryDate}. Click
                      &ldquo;Add Food&rdquo; to log a meal.
                    </div>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-left text-sm">
                        <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold uppercase tracking-wider text-slate-500">
                          <tr>
                            <th className="px-5 py-3">Food Name</th>
                            <th className="px-4 py-3">Quantity</th>
                            <th className="px-4 py-3 text-right">Calories</th>
                            <th className="px-4 py-3 text-right">Protein</th>
                            <th className="px-4 py-3 text-right">Carbs</th>
                            <th className="px-4 py-3 text-right">Fat</th>
                            <th className="px-4 py-3 text-right">Fiber</th>
                            <th className="px-5 py-3 text-right">Actions</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {items.map((item) => (
                            <tr key={item.id} className="transition-colors hover:bg-slate-50/70">
                              <td className="px-5 py-3.5 font-medium text-slate-900">
                                <div className="flex flex-wrap items-center gap-2">
                                  <span>{item.name}</span>
                                  <Badge variant="outline" className="text-[10px] font-normal">
                                    {sourceBadgeLabel(item.source)}
                                  </Badge>
                                </div>
                              </td>
                              <td className="px-4 py-3.5 text-slate-600 tabular-nums">
                                {item.quantity}
                              </td>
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
                              <td className="px-4 py-3.5 text-right text-slate-500 tabular-nums">
                                {item.fiber ?? 0}g
                              </td>
                              <td className="px-5 py-3.5 text-right">
                                <div className="inline-flex items-center gap-1">
                                  <Button
                                    type="button"
                                    size="icon"
                                    variant="ghost"
                                    aria-label={`Edit ${item.name}`}
                                    onClick={() =>
                                      setEditingEntry({
                                        ...item,
                                        mealName,
                                        nextMeal: mealName,
                                        unitName: item.unitName || 'grams',
                                        unitQuantityInput: String(
                                          item.unitQuantity ?? item.quantityGrams ?? 100
                                        ),
                                      })
                                    }
                                  >
                                    <Pencil className="h-4 w-4 text-slate-500" />
                                  </Button>
                                  <Button
                                    type="button"
                                    size="icon"
                                    variant="ghost"
                                    aria-label={`Delete ${item.name}`}
                                    onClick={() => setDeleteTarget({ mealName, item })}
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
              ) : null}
            </Card>
          )
        })}
      </div>

      {/* Charts Section */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* 1. Daily Calorie Progress Chart */}
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Flame className="h-4 w-4 text-emerald-600" />
              Calorie Target vs Consumed
            </CardTitle>
          </CardHeader>
          <CardContent className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={calorieBarData} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="Target" fill="#94a3b8" radius={[6, 6, 0, 0]} />
                <Bar
                  dataKey="Consumed"
                  fill={isOverTarget ? '#e11d48' : '#059669'}
                  radius={[6, 6, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* 2. Macronutrient Distribution Chart */}
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <PieChartIcon className="h-4 w-4 text-emerald-600" />
              Macronutrient Distribution (kcal)
            </CardTitle>
          </CardHeader>
          <CardContent className="h-56">
            {macroChartData.length === 0 ? (
              <div className="flex h-full items-center justify-center text-center text-xs text-slate-400">
                Log meals on {selectedDiaryDate} to view macro breakdown.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={macroChartData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={72}
                    paddingAngle={3}
                  >
                    {macroChartData.map((entry, idx) => (
                      <Cell key={entry.name} fill={MACRO_COLORS[idx % MACRO_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(v) => `${v} kcal`} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        {/* 3. Meal-wise Calorie Distribution */}
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <Utensils className="h-4 w-4 text-emerald-600" />
              Meal-wise Calories
            </CardTitle>
          </CardHeader>
          <CardContent className="h-56">
            {caloriesConsumed <= 0 ? (
              <div className="flex h-full items-center justify-center text-center text-xs text-slate-400">
                No meal calories logged on {selectedDiaryDate} yet.
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={mealChartData} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip formatter={(v) => `${v} kcal`} />
                  <Bar dataKey="calories" fill="#10b981" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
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
            <DialogDescription>
              Update quantity ({editingEntry?.unitName || 'grams'}) or meal category for{' '}
              {editingEntry?.name}. Nutritional totals recalculate from stored snapshots.
            </DialogDescription>
          </DialogHeader>

          {editingEntry && (
            <form onSubmit={handleSaveEdit} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="edit-food-meal">Meal Category</Label>
                <Select
                  id="edit-food-meal"
                  value={editingEntry.nextMeal}
                  onChange={(e) => setEditingEntry({ ...editingEntry, nextMeal: e.target.value })}
                >
                  {MEAL_SECTIONS.map((m) => (
                    <option key={m} value={m}>
                      {m === 'Evening Snacks' ? 'Evening Snacks / Snacks' : m}
                    </option>
                  ))}
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="edit-food-qty">
                  Quantity ({editingEntry.unitName || 'grams'})
                </Label>
                <Input
                  id="edit-food-qty"
                  type="number"
                  step={
                    editingEntry.unitName === 'pieces' || editingEntry.unitName === 'slices'
                      ? '0.5'
                      : '5'
                  }
                  min={
                    editingEntry.unitName === 'pieces' || editingEntry.unitName === 'slices'
                      ? '0.25'
                      : '1'
                  }
                  max="5000"
                  value={editingEntry.unitQuantityInput}
                  onChange={(e) =>
                    setEditingEntry({ ...editingEntry, unitQuantityInput: e.target.value })
                  }
                />
              </div>

              <DialogFooter>
                <Button type="button" variant="outline" onClick={() => setEditingEntry(null)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={isUpdating}>
                  {isUpdating ? 'Saving...' : 'Save Changes'}
                </Button>
              </DialogFooter>
            </form>
          )}
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog open={Boolean(deleteTarget)} onOpenChange={(open) => !open && setDeleteTarget(null)}>
        <DialogContent onClose={() => setDeleteTarget(null)}>
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-rose-700">
              <AlertTriangle className="h-5 w-5" />
              Confirm Entry Deletion
            </DialogTitle>
            <DialogDescription>
              Remove <strong>{deleteTarget?.item?.name}</strong> ({deleteTarget?.item?.quantity}) from{' '}
              {deleteTarget?.mealName}? This updates your daily calorie and macro totals immediately.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setDeleteTarget(null)}>
              Cancel
            </Button>
            <Button
              type="button"
              variant="destructive"
              disabled={isDeleting}
              onClick={handleConfirmDelete}
              className="bg-rose-600 text-white hover:bg-rose-700"
            >
              {isDeleting ? 'Deleting...' : 'Delete Entry'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
