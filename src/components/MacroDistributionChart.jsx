import React from 'react'
import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { PieChart as PieIcon } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

const COLORS = ['#059669', '#d97706', '#0284c7']

export function MacroDistributionChart({ proteinG = 0, carbsG = 0, fatG = 0 }) {
  const pCal = Math.round(proteinG * 4)
  const cCal = Math.round(carbsG * 4)
  const fCal = Math.round(fatG * 9)
  const total = pCal + cCal + fCal

  const data =
    total > 0
      ? [
          { name: `Protein (${proteinG}g)`, value: pCal },
          { name: `Carbs (${carbsG}g)`, value: cCal },
          { name: `Fat (${fatG}g)`, value: fCal },
        ]
      : []

  return (
    <Card className="h-full">
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-base">
          <PieIcon className="h-4 w-4 text-emerald-600" />
          Macronutrient Calorie Share
        </CardTitle>
        <CardDescription>Calorie distribution from consumed protein, carbs, and fat</CardDescription>
      </CardHeader>
      <CardContent className="h-64">
        {data.length === 0 ? (
          <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 text-center text-xs text-slate-500">
            No food entries logged in this date range yet. Log meals to see macro calorie shares.
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="48%"
                innerRadius={52}
                outerRadius={80}
                paddingAngle={3}
              >
                {data.map((entry, idx) => (
                  <Cell key={entry.name} fill={COLORS[idx % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip formatter={(val) => `${val} kcal (${Math.round((val / total) * 100)}%)`} />
              <Legend wrapperStyle={{ fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  )
}

