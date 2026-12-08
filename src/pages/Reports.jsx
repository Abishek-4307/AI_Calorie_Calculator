import React, { useState } from 'react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'
import { Award, Download, Flame, Scale, Utensils } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { StatCard } from '@/components/StatCard'
import { REPORTS_DATA } from '@/data/dashboardData'
import { toast } from 'sonner'

export default function Reports() {
  const [period, setPeriod] = useState('weekly')
  const report = REPORTS_DATA[period]

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-xs sm:flex-row sm:items-center">
        <div>
          <h2 className="font-display text-lg font-bold text-slate-900">
            Nutrition & Calorie Summary Reports
          </h2>
          <p className="text-sm text-slate-500">
            Showing aggregated insights for {report.periodLabel}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Tabs value={period} onValueChange={setPeriod} className="w-auto">
            <TabsList>
              <TabsTrigger value="weekly">Weekly Report</TabsTrigger>
              <TabsTrigger value="monthly">Monthly Report</TabsTrigger>
            </TabsList>
          </Tabs>

          <Button
            variant="outline"
            size="sm"
            onClick={() =>
              toast.success(`${period === 'weekly' ? 'Weekly' : 'Monthly'} report summary exported!`)
            }
          >
            <Download className="h-4 w-4" />
            Export Summary
          </Button>
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <StatCard
          title="Average Calorie Consumption"
          value={report.avgCalories.toLocaleString()}
          unit="kcal/day"
          subtitle={report.periodLabel}
          icon={Flame}
          accent="emerald"
        />
        <StatCard
          title="Weight Change"
          value={report.weightChange > 0 ? `+${report.weightChange}` : report.weightChange}
          unit="kg"
          subtitle="Steady calorie-deficit progress"
          icon={Scale}
          accent="teal"
        />
        <Card>
          <CardContent className="p-5 sm:p-6">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm font-medium text-slate-500">Goal Completion</p>
                <p className="mt-1 font-display text-3xl font-bold text-emerald-700 tabular-nums">
                  {report.goalCompletion}%
                </p>
              </div>
              <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-emerald-100 bg-emerald-50 text-emerald-600">
                <Award className="h-5 w-5" />
              </div>
            </div>
            <Progress value={report.goalCompletion} className="mt-4 h-2.5" />
          </CardContent>
        </Card>
      </div>

      {/* Macro Averages */}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          title="Average Protein Consumption"
          value={report.avgProtein}
          unit="g/day"
          subtitle="Target: 150g/day"
          icon={Utensils}
          accent="emerald"
        />
        <StatCard
          title="Average Carbohydrate Consumption"
          value={report.avgCarbs}
          unit="g/day"
          subtitle="Target: 220g/day"
          icon={Utensils}
          accent="slate"
        />
        <StatCard
          title="Average Fat Consumption"
          value={report.avgFat}
          unit="g/day"
          subtitle="Target: 68g/day"
          icon={Utensils}
          accent="slate"
        />
      </div>

      {/* Chart */}
      <Card>
        <CardHeader>
          <CardTitle>
            {period === 'weekly' ? 'Weekly' : 'Monthly'} Calorie & Macro Breakdown
          </CardTitle>
          <CardDescription>
            Compare average calories alongside protein, carbohydrate, and fat intake
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="h-80 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={report.dailyBreakdown}
                margin={{ top: 10, right: 12, left: -12, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                <XAxis
                  dataKey="label"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#64748b', fontSize: 12 }}
                />
                <YAxis
                  yAxisId="left"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#64748b', fontSize: 12 }}
                />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: '#64748b', fontSize: 12 }}
                />
                <Tooltip
                  contentStyle={{
                    borderRadius: '12px',
                    border: '1px solid #e2e8f0',
                    fontSize: '12px',
                  }}
                />
                <Legend />
                <Bar
                  yAxisId="left"
                  dataKey="calories"
                  name="Calories (kcal)"
                  fill="#16a34a"
                  radius={[6, 6, 0, 0]}
                />
                <Bar
                  yAxisId="right"
                  dataKey="protein"
                  name="Protein (g)"
                  fill="#0f766e"
                  radius={[6, 6, 0, 0]}
                />
                <Bar
                  yAxisId="right"
                  dataKey="carbs"
                  name="Carbs (g)"
                  fill="#64748b"
                  radius={[6, 6, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

