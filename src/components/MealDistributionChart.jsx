import React from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Utensils } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

export function MealDistributionChart({ mealsData }) {
  const meals = mealsData?.meals || []
  const hasEntries = Boolean(mealsData?.has_entries)

  const chartData = meals.map((m) => ({
    name: m.display_name || m.meal_type,
    calories: Math.round(m.total_calories || 0),
    percentage: m.percentage || 0,
  }))

  return (
    <Card className="h-full">
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-base">
          <Utensils className="h-4 w-4 text-emerald-600" />
          Meal-wise Calorie Distribution
        </CardTitle>
        <CardDescription>Breakfast, Lunch, Snacks, and Dinner share from PostgreSQL</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {!hasEntries ? (
          <div className="flex h-52 items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 text-center text-xs text-slate-500">
            No meal records found for the selected date range.
          </div>
        ) : (
          <>
            <div className="h-48">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 8, right: 8, left: -14, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <Tooltip
                    formatter={(val, _name, props) => [
                      `${val} kcal (${props.payload.percentage}%)`,
                      'Calories',
                    ]}
                  />
                  <Bar dataKey="calories" fill="#059669" radius={[6, 6, 0, 0]} maxBarSize={42} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
              {meals.map((m) => (
                <div key={m.meal_type} className="rounded-lg border border-slate-100 bg-slate-50 p-2.5 text-center">
                  <p className="text-xs font-medium text-slate-500">{m.display_name}</p>
                  <p className="mt-0.5 text-sm font-bold text-slate-900 tabular-nums">
                    {Math.round(m.total_calories)} kcal
                  </p>
                  <p className="text-[11px] font-medium text-emerald-700 tabular-nums">{m.percentage}%</p>
                </div>
              ))}
            </div>
          </>
        )}
      </CardContent>
    </Card>
  )
}

