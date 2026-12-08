import React, { useEffect, useState } from 'react'
import { Droplets, Flame, Loader2, Wheat } from 'lucide-react'
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from 'recharts'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { useApp } from '@/context/AppContext'
import { api } from '@/services/api'

const COLORS = ['#16a34a', '#10b981', '#334155']

export default function NutritionCalculator() {
  const { targets, totals } = useApp()
  const [apiNutrition, setApiNutrition] = useState(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    let active = true
    api
      .getDailyNutrition()
      .then((data) => {
        if (active) setApiNutrition(data)
      })
      .catch(() => {
        // Fallback to local context values
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const calorieTarget = apiNutrition?.calorie_target ?? targets.dailyCalories
  const proteinTarget = apiNutrition?.protein_target ?? targets.protein
  const carbsTarget = apiNutrition?.carbohydrate_target ?? targets.carbs
  const fatTarget = apiNutrition?.fat_target ?? targets.fat
  const fiberTarget = apiNutrition?.fiber_target ?? targets.fiber
  const waterTarget = apiNutrition?.water_target ?? targets.waterLiters

  const nutritionCards = [
    {
      title: 'Daily Calories',
      consumed: apiNutrition?.calories ?? totals.calories,
      target: calorieTarget,
      unit: 'kcal',
      color: 'bg-emerald-600',
    },
    {
      title: 'Protein Target',
      consumed: apiNutrition?.protein ?? totals.protein,
      target: proteinTarget,
      unit: 'g',
      color: 'bg-emerald-600',
    },
    {
      title: 'Carbohydrate Target',
      consumed: apiNutrition?.carbohydrates ?? totals.carbs,
      target: carbsTarget,
      unit: 'g',
      color: 'bg-emerald-500',
    },
    {
      title: 'Fat Target',
      consumed: apiNutrition?.fat ?? totals.fat,
      target: fatTarget,
      unit: 'g',
      color: 'bg-slate-700',
    },
    {
      title: 'Fiber Target',
      consumed: apiNutrition?.fiber ?? 21,
      target: fiberTarget,
      unit: 'g',
      color: 'bg-teal-600',
    },
    {
      title: 'Water Target',
      consumed: apiNutrition?.water ?? targets.waterConsumedLiters,
      target: waterTarget,
      unit: 'L',
      color: 'bg-sky-600',
    },
  ]

  const macroDistributionData = [
    { name: 'Protein (kcal)', value: proteinTarget * 4, grams: proteinTarget },
    { name: 'Carbs (kcal)', value: carbsTarget * 4, grams: carbsTarget },
    { name: 'Fat (kcal)', value: fatTarget * 9, grams: fatTarget },
  ]

  const totalMacroCalories = macroDistributionData.reduce((acc, item) => acc + item.value, 0)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between rounded-2xl border border-slate-200/80 bg-white px-5 py-3.5 shadow-xs">
        <p className="text-sm text-slate-600">
          {apiNutrition?.note || 'Daily nutrition targets and sample intake summary.'}
        </p>
        {isLoading ? (
          <Badge variant="outline" className="gap-1.5">
            <Loader2 className="h-3 w-3 animate-spin text-emerald-600" />
            Loading API...
          </Badge>
        ) : apiNutrition ? (
          <Badge variant="soft">Synced with FastAPI</Badge>
        ) : (
          <Badge variant="secondary">Offline Preview</Badge>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {nutritionCards.map((item) => {
          const pct = Math.min(100, Math.round((item.consumed / item.target) * 100))
          return (
            <Card key={item.title} className="hover:shadow-sm">
              <CardContent className="p-5">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-medium text-slate-500">{item.title}</p>
                  <Badge variant="soft" className="tabular-nums">
                    {pct}%
                  </Badge>
                </div>

                <div className="mt-2 flex items-baseline gap-1.5">
                  <span className="font-display text-2xl font-bold text-slate-900 tabular-nums">
                    {item.consumed}
                  </span>
                  <span className="text-sm text-slate-500 tabular-nums">
                    / {item.target} {item.unit}
                  </span>
                </div>

                <Progress
                  value={pct}
                  indicatorClassName={item.color}
                  className="mt-4 h-2.5 bg-slate-100"
                />
              </CardContent>
            </Card>
          )
        })}
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle>Macronutrient Calorie Split</CardTitle>
            <CardDescription>
              Caloric ratio across Protein (4 kcal/g), Carbs (4 kcal/g), and Fat (9 kcal/g)
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={macroDistributionData}
                    cx="50%"
                    cy="50%"
                    innerRadius={62}
                    outerRadius={96}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {macroDistributionData.map((entry, idx) => (
                      <Cell key={entry.name} fill={COLORS[idx % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value, name, props) => [
                      `${value} kcal (${props.payload.grams}g)`,
                      name,
                    ]}
                    contentStyle={{
                      borderRadius: '12px',
                      border: '1px solid #e2e8f0',
                      fontSize: '12px',
                    }}
                  />
                  <Legend verticalAlign="bottom" height={36} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle>Daily Target Breakdown</CardTitle>
            <CardDescription>Recommended nutrition ratios for your current plan</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {macroDistributionData.map((macro, index) => {
              const share = Math.round((macro.value / totalMacroCalories) * 100)
              return (
                <div
                  key={macro.name}
                  className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50/70 p-4"
                >
                  <div className="flex items-center gap-3">
                    <span
                      className="h-3.5 w-3.5 rounded-full"
                      style={{ backgroundColor: COLORS[index] }}
                    />
                    <div>
                      <p className="text-sm font-semibold text-slate-900">
                        {macro.name.replace(' (kcal)', '')}
                      </p>
                      <p className="text-xs text-slate-500 tabular-nums">
                        {macro.grams}g target • {macro.value} kcal
                      </p>
                    </div>
                  </div>
                  <Badge variant="outline" className="tabular-nums">
                    {share}% of calories
                  </Badge>
                </div>
              )
            })}

            <div className="grid grid-cols-3 gap-3 pt-2">
              <div className="rounded-xl bg-emerald-50/70 p-3 text-center">
                <Flame className="mx-auto h-4 w-4 text-emerald-600" />
                <p className="mt-1 text-xs font-medium text-slate-600">Target</p>
                <p className="font-display text-sm font-bold text-slate-900 tabular-nums">
                  {calorieTarget} kcal
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 text-center">
                <Wheat className="mx-auto h-4 w-4 text-emerald-600" />
                <p className="mt-1 text-xs font-medium text-slate-600">Fiber</p>
                <p className="font-display text-sm font-bold text-slate-900 tabular-nums">
                  {fiberTarget}g / day
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 text-center">
                <Droplets className="mx-auto h-4 w-4 text-sky-600" />
                <p className="mt-1 text-xs font-medium text-slate-600">Hydration</p>
                <p className="font-display text-sm font-bold text-slate-900 tabular-nums">
                  {waterTarget}L / day
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
