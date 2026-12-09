import React from 'react'
import { Flame } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

export function CalorieProgressCard({ summary, rangeLabel }) {
  const target = summary?.period_calorie_target ?? summary?.daily_calorie_target ?? 0
  const consumed = Math.round(summary?.calories_consumed ?? 0)
  const remaining = Math.round(summary?.remaining_calories ?? 0)
  const excess = Math.round(summary?.excess_calories ?? 0)
  const isOver = Boolean(summary?.is_over_target)
  const pct = Math.round(summary?.calorie_progress_percent ?? 0)
  const clampedPct = Math.min(100, Math.max(0, pct))

  const radius = 52
  const circumference = 2 * Math.PI * radius
  const strokeDashoffset = circumference - (clampedPct / 100) * circumference

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-base">
          <Flame className="h-4 w-4 text-emerald-600" />
          Calorie Progress
        </CardTitle>
        <CardDescription>{rangeLabel}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col items-center gap-5 pt-2 sm:flex-row sm:justify-between">
        <div className="relative flex h-32 w-32 shrink-0 items-center justify-center">
          <svg className="h-32 w-32 -rotate-90" viewBox="0 0 124 124">
            <circle
              cx="62"
              cy="62"
              r={radius}
              fill="none"
              stroke="#e2e8f0"
              strokeWidth="10"
            />
            <circle
              cx="62"
              cy="62"
              r={radius}
              fill="none"
              stroke={isOver ? '#e11d48' : '#059669'}
              strokeWidth="10"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={strokeDashoffset}
            />
          </svg>
          <div className="absolute text-center">
            <p className={`text-xl font-bold tabular-nums ${isOver ? 'text-rose-700' : 'text-slate-900'}`}>
              {pct}%
            </p>
            <p className="text-[11px] font-medium text-slate-500">of target</p>
          </div>
        </div>

        <div className="w-full space-y-2.5 text-sm">
          <div className="flex items-center justify-between border-b border-slate-100 pb-2">
            <span className="text-slate-500">Target</span>
            <span className="font-semibold text-slate-900 tabular-nums">
              {target.toLocaleString()} kcal
            </span>
          </div>
          <div className="flex items-center justify-between border-b border-slate-100 pb-2">
            <span className="text-slate-500">Consumed</span>
            <span className="font-semibold text-emerald-700 tabular-nums">
              {consumed.toLocaleString()} kcal
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-500">{isOver ? 'Excess' : 'Remaining'}</span>
            <span
              className={`font-semibold tabular-nums ${
                isOver ? 'text-rose-600' : 'text-slate-900'
              }`}
            >
              {isOver
                ? `+${excess.toLocaleString()} kcal`
                : `${remaining.toLocaleString()} kcal`}
            </span>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

