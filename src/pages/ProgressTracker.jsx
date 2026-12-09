import React, { useState } from 'react'
import {
  ResponsiveContainer,
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts'
import { Plus, Scale, Target, TrendingDown } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { StatCard } from '@/components/StatCard'
import { useApp } from '@/context/AppContext'
import { WEEKLY_CALORIE_DATA } from '@/data/dashboardData'
import { toast } from 'sonner'

export default function ProgressTracker() {
  const { profile, weightHistory, logWeight } = useApp()
  const [newWeight, setNewWeight] = useState(String(profile.currentWeight))

  const startingWeight = weightHistory[0]?.weight ?? profile.currentWeight
  const weightDelta = Number((profile.currentWeight - startingWeight).toFixed(1))

  const handleLogWeight = async (e) => {
    e.preventDefault()
    const num = Number(newWeight)
    if (!num || num < 25 || num > 350) {
      toast.error('Please enter a valid weight between 25 and 350 kg.')
      return
    }
    try {
      await logWeight(num)
      toast.success(`Weight logged: ${num} kg`)
    } catch (err) {
      toast.error(err.message || 'Unable to log weight.')
    }
  }

  return (
    <div className="space-y-6">
      {/* Summary & Quick Log */}
      <div className="grid gap-4 sm:grid-cols-3">
        <StatCard
          title="Current Weight"
          value={profile.currentWeight}
          unit="kg"
          subtitle={`Since start: ${weightDelta > 0 ? `+${weightDelta}` : weightDelta} kg`}
          icon={Scale}
          accent="emerald"
        />
        <StatCard
          title="Target Weight"
          value={profile.targetWeight}
          unit="kg"
          subtitle={`${Math.abs(profile.currentWeight - profile.targetWeight).toFixed(1)} kg to goal`}
          icon={Target}
          accent="slate"
        />
        <Card>
          <CardContent className="flex h-full flex-col justify-between p-5 sm:p-6">
            <div>
              <p className="text-sm font-medium text-slate-500">Log Weekly Weigh-In</p>
              <p className="mt-0.5 text-xs text-slate-400">
                Record your weight to update the trend chart
              </p>
            </div>
            <form onSubmit={handleLogWeight} className="mt-3 flex items-center gap-2">
              <Input
                type="number"
                step="0.1"
                value={newWeight}
                onChange={(e) => setNewWeight(e.target.value)}
                placeholder="kg"
                aria-label="New weight in kg"
              />
              <Button type="submit" size="sm" className="shrink-0">
                <Plus className="h-4 w-4" />
                Log
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>

      {/* Weight Progress Chart & Weekly Weight History */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader className="flex flex-row items-center justify-between space-y-0">
            <div>
              <CardTitle>Weight Progress</CardTitle>
              <CardDescription>Weekly body weight trajectory (kg)</CardDescription>
            </div>
            <Badge variant="soft" className="gap-1">
              <TrendingDown className="h-3.5 w-3.5" />
              {weightDelta <= 0 ? `${weightDelta} kg` : `+${weightDelta} kg`}
            </Badge>
          </CardHeader>
          <CardContent>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart
                  data={weightHistory}
                  margin={{ top: 10, right: 12, left: -16, bottom: 0 }}
                >
                  <defs>
                    <linearGradient id="weightGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#16a34a" stopOpacity={0.22} />
                      <stop offset="95%" stopColor="#16a34a" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis
                    dataKey="date"
                    axisLine={false}
                    tickLine={false}
                    tick={{ fill: '#64748b', fontSize: 12 }}
                  />
                  <YAxis
                    domain={['dataMin - 1', 'dataMax + 1']}
                    axisLine={false}
                    tickLine={false}
                    tick={{ fill: '#64748b', fontSize: 12 }}
                  />
                  <Tooltip
                    formatter={(val) => [`${val} kg`, 'Weight']}
                    contentStyle={{
                      borderRadius: '12px',
                      border: '1px solid #e2e8f0',
                      fontSize: '12px',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="weight"
                    stroke="#16a34a"
                    strokeWidth={2.5}
                    fill="url(#weightGradient)"
                    dot={{ r: 4, fill: '#16a34a', strokeWidth: 2, stroke: '#ffffff' }}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle>Weekly Weight History</CardTitle>
            <CardDescription>Recorded check-ins and weekly average calories</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            <div className="max-h-76 overflow-y-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-2.5">Week</th>
                    <th className="px-4 py-2.5">Date</th>
                    <th className="px-4 py-2.5 text-right">Weight</th>
                    <th className="px-5 py-2.5 text-right">Avg Intake</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {[...weightHistory].reverse().map((row) => (
                    <tr key={`${row.week}-${row.date}`} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3 font-medium text-slate-900">{row.week}</td>
                      <td className="px-4 py-3 text-slate-500">{row.date}</td>
                      <td className="px-4 py-3 text-right font-semibold text-emerald-700 tabular-nums">
                        {row.weight} kg
                      </td>
                      <td className="px-5 py-3 text-right text-slate-600 tabular-nums">
                        {row.caloriesAvg} kcal
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Calorie Consumption Trends & Macronutrient Trends */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Calorie Consumption Trends</CardTitle>
            <CardDescription>Daily intake vs. target across the past week</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart
                  data={WEEKLY_CALORIE_DATA}
                  margin={{ top: 10, right: 12, left: -12, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis
                    dataKey="day"
                    axisLine={false}
                    tickLine={false}
                    tick={{ fill: '#64748b', fontSize: 12 }}
                  />
                  <YAxis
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
                  <Line
                    type="monotone"
                    dataKey="calories"
                    name="Consumed (kcal)"
                    stroke="#16a34a"
                    strokeWidth={2.5}
                    dot={{ r: 3.5 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="target"
                    name="Target (kcal)"
                    stroke="#94a3b8"
                    strokeDasharray="4 4"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Macronutrient Trends</CardTitle>
            <CardDescription>Daily Protein, Carbohydrates, and Fat (grams)</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={WEEKLY_CALORIE_DATA}
                  margin={{ top: 10, right: 12, left: -12, bottom: 0 }}
                >
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis
                    dataKey="day"
                    axisLine={false}
                    tickLine={false}
                    tick={{ fill: '#64748b', fontSize: 12 }}
                  />
                  <YAxis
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
                  <Bar dataKey="protein" name="Protein (g)" fill="#16a34a" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="carbs" name="Carbs (g)" fill="#10b981" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="fat" name="Fat (g)" fill="#475569" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

