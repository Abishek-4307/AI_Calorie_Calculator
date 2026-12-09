import React, { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Calculator,
  Calendar,
  Flame,
  Loader2,
  Plus,
  Scale,
  ScanLine,
  Target,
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
import { CalorieChart } from '@/components/CalorieChart'
import { AddFoodModal } from '@/components/AddFoodModal'
import { MEAL_SECTIONS, useApp } from '@/context/AppContext'
import { WEEKLY_CALORIE_DATA } from '@/data/dashboardData'
import { api } from '@/services/api'
import { toast } from 'sonner'

const TODAY_FORMATTED = new Date().toLocaleDateString('en-US', {
  weekday: 'long',
  month: 'long',
  day: 'numeric',
  year: 'numeric',
})

export default function Dashboard() {
  const { profile, targets, setTargets, meals, totals, logWeight } = useApp()
  const [addModalOpen, setAddModalOpen] = useState(false)
  const [selectedMeal, setSelectedMeal] = useState('Breakfast')
  const [weightModalOpen, setWeightModalOpen] = useState(false)
  const [weightInput, setWeightInput] = useState(String(profile.currentWeight))
  const [isSyncingDashboard, setIsSyncingDashboard] = useState(true)
  const [apiConnected, setApiConnected] = useState(false)

  useEffect(() => {
    let active = true
    api
      .getDashboard()
      .then((data) => {
        if (!active) return
        setTargets((prev) => ({
          ...prev,
          dailyCalories: data.daily_calorie_target,
          protein: data.protein_target,
          carbs: data.carbohydrate_target,
          fat: data.fat_target,
        }))
        setApiConnected(true)
      })
      .catch(() => {
        if (active) setApiConnected(false)
      })
      .finally(() => {
        if (active) setIsSyncingDashboard(false)
      })
    return () => {
      active = false
    }
  }, [setTargets])

  const remainingCalories = Math.max(0, targets.dailyCalories - totals.calories)
  const overCalories = totals.calories > targets.dailyCalories ? totals.calories - targets.dailyCalories : 0

  const initials = profile.fullName
    .split(' ')
    .map((n) => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  const weeklyChartData = useMemo(() => {
    return WEEKLY_CALORIE_DATA.map((entry, idx) =>
      idx === WEEKLY_CALORIE_DATA.length - 1
        ? { ...entry, calories: totals.calories }
        : entry
    )
  }, [totals.calories])

  const openAddFoodForMeal = (mealName) => {
    setSelectedMeal(mealName)
    setAddModalOpen(true)
  }

  const handleSaveWeight = async (e) => {
    e.preventDefault()
    const num = Number(weightInput)
    if (!num || num < 25 || num > 350) {
      toast.error('Please enter a valid weight between 25 and 350 kg.')
      return
    }
    try {
      await logWeight(num)
      toast.success(`Logged current weight: ${num} kg`)
      setWeightModalOpen(false)
    } catch (err) {
      toast.error(err.message || 'Unable to log weight.')
    }
  }

  return (
    <div className="space-y-6">
      {/* A. Welcome Section */}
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
                {isSyncingDashboard ? (
                  <Badge variant="outline" className="gap-1 text-slate-500">
                    <Loader2 className="h-3 w-3 animate-spin" />
                    Syncing API
                  </Badge>
                ) : apiConnected ? (
                  <Badge variant="outline" className="border-emerald-200 text-emerald-700">
                    API Connected
                  </Badge>
                ) : null}
              </div>
              <p className="mt-1 flex items-center gap-1.5 text-sm text-slate-500">
                <Calendar className="h-3.5 w-3.5 text-emerald-600" />
                {TODAY_FORMATTED}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <Link to="/food-scanner">
              <Button size="sm">
                <ScanLine className="h-4 w-4" />
                AI Scan Meal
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

      {/* B. Daily Calorie Overview */}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          title="Daily Calorie Goal"
          value={targets.dailyCalories.toLocaleString()}
          unit="kcal"
          subtitle={`Goal: ${profile.fitnessGoal}`}
          icon={Target}
          accent="slate"
        />
        <StatCard
          title="Calories Consumed"
          value={totals.calories.toLocaleString()}
          unit="kcal"
          subtitle={`${Math.round((totals.calories / targets.dailyCalories) * 100)}% of daily target`}
          icon={Flame}
          accent="emerald"
        />
        <StatCard
          title="Remaining Calories"
          value={remainingCalories.toLocaleString()}
          unit="kcal"
          subtitle={
            overCalories > 0
              ? `${overCalories} kcal over daily goal`
              : 'Available for today’s meals'
          }
          icon={Zap}
          accent={overCalories > 0 ? 'amber' : 'teal'}
        />
      </div>

      {/* C. Macronutrient Tracking & E. Weekly Calorie Chart */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle>Macronutrient Tracking</CardTitle>
            <CardDescription>Daily protein, carbohydrate, and fat targets</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3.5">
            <MacroProgress
              label="Protein"
              consumed={totals.protein}
              target={targets.protein}
              barClassName="bg-emerald-600"
              badgeClassName="bg-emerald-50 text-emerald-700"
            />
            <MacroProgress
              label="Carbohydrates"
              consumed={totals.carbs}
              target={targets.carbs}
              barClassName="bg-emerald-500"
              badgeClassName="bg-teal-50 text-teal-700"
            />
            <MacroProgress
              label="Fat"
              consumed={totals.fat}
              target={targets.fat}
              barClassName="bg-slate-700"
              badgeClassName="bg-slate-100 text-slate-700"
            />
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
            <div>
              <CardTitle>Weekly Calorie Consumption</CardTitle>
              <CardDescription>
                Daily intake vs. {targets.dailyCalories.toLocaleString()} kcal target
              </CardDescription>
            </div>
            <Badge variant="outline">7-Day View</Badge>
          </CardHeader>
          <CardContent>
            <CalorieChart data={weeklyChartData} targetCalories={targets.dailyCalories} height={272} />
          </CardContent>
        </Card>
      </div>

      {/* F. Quick Actions */}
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
                <span className="text-xs font-semibold">Scan Food</span>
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

      {/* D. Daily Food Summary */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-display text-lg font-semibold text-slate-900">
              Daily Food Summary
            </h3>
            <p className="text-sm text-slate-500">
              Meals logged for today across all four meal periods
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
            const mealCals = items.reduce((sum, i) => sum + i.calories, 0)

            return (
              <Card key={mealName}>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 border-b border-slate-100 pb-4">
                  <div>
                    <CardTitle className="text-base">{mealName}</CardTitle>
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
              <Button type="submit">Save Weight</Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>
    </div>
  )
}
