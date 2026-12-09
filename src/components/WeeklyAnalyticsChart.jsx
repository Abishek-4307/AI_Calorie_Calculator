import React from 'react'
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { ChevronLeft, ChevronRight, TrendingUp } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'

function CustomWeeklyTooltip({ active, payload }) {
  if (!active || !payload?.length) return null
  const row = payload[0]?.payload
  if (!row) return null
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-3 text-xs shadow-md">
      <p className="font-semibold text-slate-900">{row.date}</p>
      {row.has_records ? (
        <p className="mt-1 text-emerald-700 font-medium">
          Consumed: {row.calories_consumed} kcal ({row.entry_count} entries)
        </p>
      ) : (
        <p className="mt-1 text-slate-500 italic">No diary records logged</p>
      )}
      <p className="mt-0.5 text-slate-600">Target: {row.daily_calorie_target} kcal</p>
    </div>
  )
}

export function WeeklyAnalyticsChart({
  weeklyData,
  onPrevWeek,
  onNextWeek,
  canGoNextWeek = false,
}) {
  const days = weeklyData?.days || []
  const recordedDays = weeklyData?.recorded_days ?? 0
  const avgRecorded = weeklyData?.average_recorded_calories ?? 0

  return (
    <Card>
      <CardHeader className="flex flex-col justify-between gap-3 space-y-0 pb-3 sm:flex-row sm:items-center">
        <div>
          <CardTitle className="flex items-center gap-2 text-base">
            <TrendingUp className="h-4 w-4 text-emerald-600" />
            Weekly Calorie Analytics
          </CardTitle>
          <CardDescription>
            {weeklyData
              ? `${weeklyData.start_date} to ${weeklyData.end_date} • ${recordedDays} recorded day(s), avg ${avgRecorded} kcal`
              : '7-day intake vs daily calorie targets'}
          </CardDescription>
        </div>

        <div className="flex items-center gap-2">
          <Badge variant="outline" className="text-[11px]">
            Gaps = No records (not 0 kcal)
          </Badge>
          <div className="flex items-center rounded-lg border border-slate-200 bg-white">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-8 w-8"
              aria-label="Previous week"
              onClick={onPrevWeek}
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-8 w-8"
              aria-label="Next week"
              disabled={!canGoNextWeek}
              onClick={onNextWeek}
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </CardHeader>

      <CardContent>
        {days.length === 0 ? (
          <div className="flex h-64 items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 text-xs text-slate-500">
            No weekly analytics data available yet.
          </div>
        ) : (
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={days} margin={{ top: 10, right: 12, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                <XAxis
                  dataKey="day_label"
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip content={<CustomWeeklyTooltip />} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar
                  dataKey="calories_consumed"
                  name="Calories Consumed"
                  fill="#059669"
                  radius={[6, 6, 0, 0]}
                  maxBarSize={36}
                />
                <Line
                  type="monotone"
                  dataKey="daily_calorie_target"
                  name="Daily Target"
                  stroke="#0f172a"
                  strokeWidth={2}
                  strokeDasharray="4 4"
                  dot={{ r: 3 }}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

