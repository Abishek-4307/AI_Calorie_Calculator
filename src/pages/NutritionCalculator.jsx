import React from 'react'
import { Droplets, Flame, Wheat } from 'lucide-react'
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from 'recharts'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { useApp } from '@/context/AppContext'

const COLORS = ['#16a34a', '#10b981', '#334155']

export default function NutritionCalculator() {
  const { targets, totals } = useApp()

  const nutritionCards = [
    {
      title: 'Daily Calories',
      consumed: totals.calories,
      target: targets.dailyCalories,
      unit: 'kcal',
      color: 'bg-emerald-600',
    },
    {
      title: 'Protein Target',
      consumed: totals.protein,
      target: targets.protein,
      unit: 'g',
      color: 'bg-emerald-600',
    },
    {
      title: 'Carbohydrate Target',
      consumed: totals.carbs,
      target: targets.carbs,
      unit: 'g',
      color: 'bg-emerald-500',
    },
    {
      title: 'Fat Target',
      consumed: totals.fat,
      target: targets.fat,
      unit: 'g',
      color: 'bg-slate-700',
    },
    {
      title: 'Fiber Target',
      consumed: 21,
      target: targets.fiber,
      unit: 'g',
      color: 'bg-teal-600',
    },
    {
      title: 'Water Target',
      consumed: targets.waterConsumedLiters,
      target: targets.waterLiters,
      unit: 'L',
      color: 'bg-sky-600',
    },
  ]

  const macroDistributionData = [
    { name: 'Protein (kcal)', value: targets.protein * 4, grams: targets.protein },
    { name: 'Carbs (kcal)', value: targets.carbs * 4, grams: targets.carbs },
    { name: 'Fat (kcal)', value: targets.fat * 9, grams: targets.fat },
  ]

  const totalMacroCalories = macroDistributionData.reduce((acc, item) => acc + item.value, 0)

  return (
    <div className="space-y-6">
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
                  {targets.dailyCalories} kcal
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 text-center">
                <Wheat className="mx-auto h-4 w-4 text-emerald-600" />
                <p className="mt-1 text-xs font-medium text-slate-600">Fiber</p>
                <p className="font-display text-sm font-bold text-slate-900 tabular-nums">
                  {targets.fiber}g / day
                </p>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 text-center">
                <Droplets className="mx-auto h-4 w-4 text-sky-600" />
                <p className="mt-1 text-xs font-medium text-slate-600">Hydration</p>
                <p className="font-display text-sm font-bold text-slate-900 tabular-nums">
                  {targets.waterLiters}L / day
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

