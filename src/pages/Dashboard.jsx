import React, { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  Award,
  BarChart3,
  Calculator,
  Calendar,
  Camera,
  Flame,
  Loader2,
  Plus,
  Scale,
  ScanLine,
  Target,
  TrendingDown,
  TrendingUp,
  Utensils,
  Zap,
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Avatar } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { StatCard } from '@/components/StatCard'
import { MacroProgress } from '@/components/MacroProgress'
import { CalorieProgressCard } from '@/components/CalorieProgressCard'
import { MacroDistributionChart } from '@/components/MacroDistributionChart'
import { MealDistributionChart } from '@/components/MealDistributionChart'
import { WeeklyAnalyticsChart } from '@/components/WeeklyAnalyticsChart'
import { WeightProgressChart } from '@/components/WeightProgressChart'
import { RecentFoodActivity } from '@/components/RecentFoodActivity'
import { AddFoodModal } from '@/components/AddFoodModal'
import { MEAL_SECTIONS, useApp } from '@/context/AppContext'
import { api } from '@/services/api'
import { toast } from 'sonner'

function shiftIsoDays(baseStr, delta) {
  const [y, m, d] = baseStr.split('-').map(Number)
  return new Date(Date.UTC(y, m - 1, d + delta)).toISOString().slice(0, 10)
}

export default function Dashboard() {
  const { profile, meals, logWeight } = useApp()

  const [todayStr] = useState(() => new Date().toISOString().slice(0, 10))
  const [todayLabel] = useState(() =>
    new Date().toLocaleDateString('en-US', {
      weekday: 'long',
      month: 'long',
      day: 'numeric',
      year: 'numeric',
    })
  )

  // Date filter preset: today | yesterday | 7d | 30d | custom
  const [filterMode, setFilterMode] = useState('today')
  const [customStart, setCustomStart] = useState(() => shiftIsoDays(todayStr, -6))
  const [customEnd, setCustomEnd] = useState(() => todayStr)

  // Weekly & Monthly selectors
  const [weekStart, setWeekStart] = useState(() => shiftIsoDays(todayStr, -6))
  const [monthValue, setMonthValue] = useState(() => todayStr.slice(0, 7))
  const [recentPage, setRecentPage] = useState(1)

  // Live backend analytics state
  const [summaryData, setSummaryData] = useState(null)
  const [mealsData, setMealsData] = useState(null)
  const [weeklyData, setWeeklyData] = useState(null)
  const [monthlyData, setMonthlyData] = useState(null)
  const [weightData, setWeightData] = useState(null)
  const [recentData, setRecentData] = useState(null)

  const [isLoading, setIsLoading] = useState(true)
  const [dashboardError, setDashboardError] = useState('')

  // Modals
  const [addModalOpen, setAddModalOpen] = useState(false)
  const [selectedMeal, setSelectedMeal] = useState('Breakfast')
  const [weightModalOpen, setWeightModalOpen] = useState(false)
  const [weightInput, setWeightInput] = useState(String(profile.currentWeight))
  const [savingWeight, setSavingWeight] = useState(false)

  const buildFilterParams = useCallback(() => {
    if (filterMode === 'today') return { date: todayStr }
    if (filterMode === 'yesterday') return { date: shiftIsoDays(todayStr, -1) }
    if (filterMode === '7d') return { start_date: shiftIsoDays(todayStr, -6), end_date: todayStr }
    if (filterMode === '30d') return { start_date: shiftIsoDays(todayStr, -29), end_date: todayStr }
    return {
      start_date: customStart || todayStr,
      end_date: customEnd && customEnd >= customStart ? customEnd : customStart || todayStr,
    }
  }, [customEnd, customStart, filterMode, todayStr])

  const fetchAllAnalytics = useCallback(async () => {
    setIsLoading(true)
    setDashboardError('')
    try {
      const rangeParams = buildFilterParams()
      const [yStr, mStr] = monthValue.split('-')
      const [sumRes, mealRes, weekRes, monthRes, wtRes, recRes] = await Promise.all([
        api.getDashboardSummary(rangeParams),
        api.getDashboardMeals(rangeParams),
        api.getWeeklyAnalytics(weekStart),
        api.getMonthlyAnalytics({ year: Number(yStr), month: Number(mStr) }),
        api.getDashboardWeight(),
        api.getDashboardRecent({ page: recentPage, limit: 6 }),
      ])
      setSummaryData(sumRes)
      setMealsData(mealRes)
      setWeeklyData(weekRes)
      setMonthlyData(monthRes)
      setWeightData(wtRes)
      setRecentData(recRes)
    } catch (err) {
      setDashboardError(err?.response?.data?.detail || 'Unable to load dashboard analytics from backend.')
    } finally {
      setIsLoading(false)
    }
  }, [buildFilterParams, monthValue, recentPage, weekStart])

  useEffect(() => {
    let active = true
    ;(async () => {
      if (active) await fetchAllAnalytics()
    })()
    return () => {
      active = false
    }
  }, [fetchAllAnalytics, meals])

  const initials = profile.fullName
    .split(' ')
    .map((n) => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  const rangeLabel = (() => {
    if (filterMode === 'today') return `Today (${todayStr})`
    if (filterMode === 'yesterday') return `Yesterday (${shiftIsoDays(todayStr, -1)})`
    if (filterMode === '7d') return 'Last 7 Days'
    if (filterMode === '30d') return 'Last 30 Days'
    return `${customStart} to ${customEnd}`
  })()

  const targetCal = summaryData?.period_calorie_target ?? summaryData?.daily_calorie_target ?? 0
  const consumedCal = Math.round(summaryData?.calories_consumed ?? 0)
  const remainingCal = Math.round(summaryData?.remaining_calories ?? 0)
  const excessCal = Math.round(summaryData?.excess_calories ?? 0)
  const isOver = Boolean(summaryData?.is_over_target)
  const pctCal = Math.round(summaryData?.calorie_progress_percent ?? 0)

  const handleSaveWeight = async (e) => {
    e.preventDefault()
    if (savingWeight) return
    const num = Number(weightInput)
    if (!num || num < 25 || num > 350) {
      toast.error('Please enter a valid weight between 25 and 350 kg.')
      return
    }
    setSavingWeight(true)
    try {
      await logWeight(num)
      await fetchAllAnalytics()
      toast.success(`Logged current weight: ${num} kg`)
      setWeightModalOpen(false)
    } catch (err) {
      toast.error(err.message || 'Unable to log weight.')
    } finally {
      setSavingWeight(false)
    }
  }

  const openAddFoodForMeal = (mealName) => {
    setSelectedMeal(mealName)
    setAddModalOpen(true)
  }

  const defaultWeekStart = shiftIsoDays(todayStr, -6)
  const canGoNextWeek = weekStart < defaultWeekStart

  return (
    <div className="space-y-6">
      {/* A. Welcome + AI Food Scanner CTA */}
      <Card className="border-slate-200/80 bg-white">
        <CardContent className="flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center sm:p-6">
          <div className="flex items-center gap-4">
            <Avatar className="h-12 w-12 text-base">{initials || 'NP'}</Avatar>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="font-display text-xl font-bold text-slate-900 sm:text-2xl">
                  Welcome back, {profile.fullName.split(' ')[0]}
                </h2>
                <Badge variant="soft">{profile.fitnessGoal}</Badge>
                {isLoading ? (
                  <Badge variant="outline" className="gap-1 text-slate-500">
                    <Loader2 className="h-3 w-3 animate-spin" />
                    Syncing
                  </Badge>
                ) : (
                  <Badge variant="outline" className="border-emerald-200 text-emerald-700">
                    PostgreSQL Live
                  </Badge>
                )}
              </div>
              <p className="mt-1 flex items-center gap-1.5 text-sm text-slate-500">
                <Calendar className="h-3.5 w-3.5 text-emerald-600" />
                {todayLabel}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <Link to="/food-scanner">
              <Button size="sm">
                <Camera className="h-4 w-4" />
                Scan Your Food
              </Button>
            </Link>
            <Button
              size="sm"
              variant="outline"
              onClick={() => openAddFoodForMeal('Breakfast')}
            >
              <Plus className="h-4 w-4" />
              Quick Log Food
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Date Filter Bar */}
      <Card>
        <CardContent className="flex flex-col gap-3 p-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap items-center gap-1.5">
            {[
              { id: 'today', label: 'Today' },
              { id: 'yesterday', label: 'Yesterday' },
              { id: '7d', label: 'Last 7 Days' },
              { id: '30d', label: 'Last 30 Days' },
              { id: 'custom', label: 'Custom Range' },
            ].map((opt) => (
              <Button
                key={opt.id}
                type="button"
                size="sm"
                variant={filterMode === opt.id ? 'default' : 'outline'}
                onClick={() => setFilterMode(opt.id)}
              >
                {opt.label}
              </Button>
            ))}
          </div>

          {filterMode === 'custom' ? (
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <Label htmlFor="dash-start" className="text-xs text-slate-500">
                From
              </Label>
              <Input
                id="dash-start"
                type="date"
                max={customEnd || todayStr}
                value={customStart}
                onChange={(e) => e.target.value && setCustomStart(e.target.value)}
                className="h-8 w-36"
              />
              <Label htmlFor="dash-end" className="text-xs text-slate-500">
                To
              </Label>
              <Input
                id="dash-end"
                type="date"
                min={customStart}
                max={todayStr}
                value={customEnd}
                onChange={(e) => e.target.value && setCustomEnd(e.target.value)}
                className="h-8 w-36"
              />
            </div>
          ) : (
            <p className="text-xs font-medium text-slate-500">
              Showing analytics for: <strong className="text-slate-800">{rangeLabel}</strong>
            </p>
          )}
        </CardContent>
      </Card>

      {dashboardError ? (
        <Card className="border-rose-200 bg-rose-50/70">
          <CardContent className="flex items-center gap-3 p-4 text-sm text-rose-800">
            <AlertTriangle className="h-5 w-5 shrink-0 text-rose-600" />
            <span>{dashboardError}</span>
          </CardContent>
        </Card>
      ) : null}

      {/* Loading Skeleton or Summary Cards */}
      {isLoading && !summaryData ? (
        <div className="grid gap-4 sm:grid-cols-3">
          {[1, 2, 3].map((idx) => (
            <Card key={idx}>
              <CardContent className="p-6">
                <div className="h-4 w-28 animate-pulse rounded bg-slate-200" />
                <div className="mt-3 h-8 w-36 animate-pulse rounded bg-slate-200" />
              </CardContent>
            </Card>
          ))}
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-3">
          <StatCard
            title={summaryData?.days_in_range > 1 ? 'Period Calorie Target' : 'Daily Calorie Target'}
            value={targetCal.toLocaleString()}
            unit="kcal"
            subtitle={summaryData?.target_source || `Goal: ${profile.fitnessGoal}`}
            icon={Target}
            accent="slate"
          />
          <StatCard
            title="Calories Consumed"
            value={consumedCal.toLocaleString()}
            unit="kcal"
            subtitle={`${pctCal}% of target (${summaryData?.entry_count ?? 0} entries)`}
            icon={Flame}
            accent="emerald"
          />
          <StatCard
            title={isOver ? 'Calories Exceeded' : 'Calories Remaining'}
            value={isOver ? `+${excessCal.toLocaleString()}` : remainingCal.toLocaleString()}
            unit="kcal"
            subtitle={
              isOver
                ? `${excessCal.toLocaleString()} kcal above target`
                : `Available for ${rangeLabel}`
            }
            icon={Zap}
            accent={isOver ? 'amber' : 'teal'}
          />
        </div>
      )}

      {/* Daily Calorie Progress + Macronutrient Analytics (including Fiber & Donut) */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-5">
          <CalorieProgressCard summary={summaryData} rangeLabel={rangeLabel} />
          <MacroDistributionChart
            proteinG={summaryData?.protein?.consumed ?? 0}
            carbsG={summaryData?.carbohydrates?.consumed ?? 0}
            fatG={summaryData?.fat?.consumed ?? 0}
          />
        </div>

        <div className="space-y-6 lg:col-span-7">
          <Card>
            <CardHeader className="pb-3">
              <CardTitle>Macronutrient &amp; Fiber Progress</CardTitle>
              <CardDescription>
                Actual intake vs targets from Phases 5, 6, and 10 ({rangeLabel})
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 sm:grid-cols-2">
              <MacroProgress
                label="Protein"
                consumed={summaryData?.protein?.consumed ?? 0}
                target={summaryData?.protein?.target ?? 150}
                barClassName="bg-emerald-600"
                badgeClassName="bg-emerald-50 text-emerald-700"
              />
              <MacroProgress
                label="Carbohydrates"
                consumed={summaryData?.carbohydrates?.consumed ?? 0}
                target={summaryData?.carbohydrates?.target ?? 220}
                barClassName="bg-amber-500"
                badgeClassName="bg-amber-50 text-amber-700"
              />
              <MacroProgress
                label="Fat"
                consumed={summaryData?.fat?.consumed ?? 0}
                target={summaryData?.fat?.target ?? 68}
                barClassName="bg-sky-600"
                badgeClassName="bg-sky-50 text-sky-700"
              />
              <MacroProgress
                label="Fiber"
                consumed={summaryData?.fiber?.consumed ?? 0}
                target={summaryData?.fiber?.target ?? 30}
                barClassName="bg-purple-600"
                badgeClassName="bg-purple-50 text-purple-700"
              />
            </CardContent>
          </Card>

          <MealDistributionChart mealsData={mealsData} />
        </div>
      </div>

      {/* Weekly Analytics Chart */}
      <WeeklyAnalyticsChart
        weeklyData={weeklyData}
        onPrevWeek={() => setWeekStart((prev) => shiftIsoDays(prev, -7))}
        onNextWeek={() =>
          setWeekStart((prev) => {
            const candidate = shiftIsoDays(prev, 7)
            return candidate > defaultWeekStart ? defaultWeekStart : candidate
          })
        }
        canGoNextWeek={canGoNextWeek}
      />

      {/* Monthly Analytics Section */}
      <Card>
        <CardHeader className="flex flex-col justify-between gap-3 space-y-0 pb-3 sm:flex-row sm:items-center">
          <div>
            <CardTitle className="flex items-center gap-2 text-base">
              <BarChart3 className="h-4 w-4 text-emerald-600" />
              Monthly Nutrition Analytics
            </CardTitle>
            <CardDescription>
              Averages calculated strictly across days with recorded food diary entries
            </CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <Label htmlFor="month-picker" className="text-xs text-slate-500">
              Month
            </Label>
            <Input
              id="month-picker"
              type="month"
              max={todayStr.slice(0, 7)}
              value={monthValue}
              onChange={(e) => e.target.value && setMonthValue(e.target.value)}
              className="h-8 w-40"
            />
          </div>
        </CardHeader>

        <CardContent>
          {!monthlyData || monthlyData.days_with_records === 0 ? (
            <div className="flex h-28 items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 text-xs text-slate-500">
              No food diary entries recorded in {monthlyData?.month_label || monthValue}.
            </div>
          ) : (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3.5">
                <p className="text-xs text-slate-500">Avg. Daily Calories</p>
                <p className="mt-1 text-xl font-bold text-slate-900 tabular-nums">
                  {monthlyData.average_calories} kcal
                </p>
                <p className="mt-0.5 text-[11px] text-slate-500">
                  Across {monthlyData.days_with_records} recorded day(s)
                </p>
              </div>

              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3.5">
                <p className="text-xs text-slate-500">Avg. Daily Macros</p>
                <p className="mt-1 text-sm font-bold text-slate-900 tabular-nums">
                  P {monthlyData.average_protein}g · C {monthlyData.average_carbohydrates}g
                </p>
                <p className="mt-0.5 text-xs text-slate-600 tabular-nums">
                  Fat {monthlyData.average_fat}g · Fiber {monthlyData.average_fiber}g
                </p>
              </div>

              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3.5">
                <p className="flex items-center gap-1 text-xs text-slate-500">
                  <TrendingUp className="h-3.5 w-3.5 text-amber-600" />
                  High / <TrendingDown className="h-3.5 w-3.5 text-emerald-600" /> Low Day
                </p>
                <p className="mt-1 text-sm font-semibold text-slate-900 tabular-nums">
                  High: {monthlyData.highest_calorie_day?.calories} kcal ({monthlyData.highest_calorie_day?.date})
                </p>
                <p className="mt-0.5 text-xs text-slate-600 tabular-nums">
                  Low: {monthlyData.lowest_calorie_day?.calories} kcal ({monthlyData.lowest_calorie_day?.date})
                </p>
              </div>

              <div className="rounded-xl border border-emerald-100 bg-emerald-50/50 p-3.5">
                <p className="flex items-center gap-1 text-xs text-emerald-800">
                  <Award className="h-3.5 w-3.5" />
                  Target Adherence
                </p>
                <p className="mt-1 text-xl font-bold text-emerald-800 tabular-nums">
                  {monthlyData.days_within_target} / {monthlyData.days_with_records} days
                </p>
                <p className="mt-0.5 text-[11px] text-emerald-700">
                  {monthlyData.total_entries} total meals logged
                </p>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Weight Progress + Recent Food Activity */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-6">
          <WeightProgressChart weightData={weightData} />
        </div>
        <div className="lg:col-span-6">
          <RecentFoodActivity recentData={recentData} onPageChange={setRecentPage} />
        </div>
      </div>

      {/* Quick Actions */}
      <Card>
        <CardHeader className="pb-3">
          <CardTitle className="text-base">Quick Actions</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <Link to="/calorie-calculator">
              <Button variant="outline" className="h-auto w-full flex-col gap-2 py-4">
                <Calculator className="h-5 w-5 text-emerald-600" />
                <span className="text-xs font-semibold">Calculate Calories</span>
              </Button>
            </Link>
            <Link to="/food-scanner">
              <Button variant="outline" className="h-auto w-full flex-col gap-2 py-4">
                <ScanLine className="h-5 w-5 text-emerald-600" />
                <span className="text-xs font-semibold">Scan Your Food</span>
              </Button>
            </Link>
            <Button
              variant="outline"
              onClick={() => openAddFoodForMeal('Lunch')}
              className="h-auto w-full flex-col gap-2 py-4"
            >
              <Utensils className="h-5 w-5 text-emerald-600" />
              <span className="text-xs font-semibold">Add Food</span>
            </Button>
            <Button
              variant="outline"
              onClick={() => {
                setWeightInput(String(profile.currentWeight))
                setWeightModalOpen(true)
              }}
              className="h-auto w-full flex-col gap-2 py-4"
            >
              <Scale className="h-5 w-5 text-emerald-600" />
              <span className="text-xs font-semibold">Track Weight</span>
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Today's Quick Meal Summary */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-display text-lg font-semibold text-slate-900">
              Today&apos;s Meal Breakdown
            </h3>
            <p className="text-sm text-slate-500">
              Quick add or jump into the full Food Diary
            </p>
          </div>
          <Link to="/food-diary">
            <Button variant="ghost" size="sm">
              Open Full Diary
            </Button>
          </Link>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          {MEAL_SECTIONS.map((mealName) => {
            const items = meals[mealName] || []
            const mealCals = Math.round(items.reduce((sum, i) => sum + (Number(i.calories) || 0), 0))

            return (
              <Card key={mealName}>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 border-b border-slate-100 pb-4">
                  <div>
                    <CardTitle className="text-base">
                      {mealName === 'Evening Snacks' ? 'Snacks' : mealName}
                    </CardTitle>
                    <CardDescription className="tabular-nums">
                      {mealCals} kcal • {items.length} {items.length === 1 ? 'item' : 'items'}
                    </CardDescription>
                  </div>
                  <Button
                    size="sm"
                    variant="soft"
                    onClick={() => openAddFoodForMeal(mealName)}
                  >
                    <Plus className="h-3.5 w-3.5" />
                    Add Food
                  </Button>
                </CardHeader>

                <CardContent className="p-4">
                  {items.length === 0 ? (
                    <p className="py-4 text-center text-sm text-slate-400">
                      No food logged for {mealName.toLowerCase()} yet.
                    </p>
                  ) : (
                    <ul className="divide-y divide-slate-100">
                      {items.map((item) => (
                        <li
                          key={item.id}
                          className="flex items-center justify-between gap-3 py-2.5 first:pt-0 last:pb-0"
                        >
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium text-slate-900">
                              {item.name}
                            </p>
                            <p className="text-xs text-slate-500">
                              {item.quantity} • P {item.protein}g • C {item.carbs}g • F {item.fat}g
                            </p>
                          </div>
                          <span className="shrink-0 text-sm font-semibold text-slate-800 tabular-nums">
                            {item.calories} kcal
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </CardContent>
              </Card>
            )
          })}
        </div>
      </div>

      <AddFoodModal
        open={addModalOpen}
        onOpenChange={setAddModalOpen}
        defaultMeal={selectedMeal}
      />

      <Dialog open={weightModalOpen} onOpenChange={setWeightModalOpen}>
        <DialogContent onClose={() => setWeightModalOpen(false)}>
          <DialogHeader>
            <DialogTitle>Log Current Weight</DialogTitle>
            <DialogDescription>
              Update your weight to track progress toward your {profile.targetWeight} kg goal.
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSaveWeight} className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="quick-weight">Weight (kg)</Label>
              <Input
                id="quick-weight"
                type="number"
                step="0.1"
                value={weightInput}
                onChange={(e) => setWeightInput(e.target.value)}
              />
            </div>
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => setWeightModalOpen(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={savingWeight}>
                {savingWeight ? 'Saving...' : 'Save Weight'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  )
}
