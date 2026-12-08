import React from 'react'
import { Progress } from '@/components/ui/progress'
import { cn } from '@/lib/utils'

export function MacroProgress({
  label,
  consumed,
  target,
  unit = 'g',
  barClassName = 'bg-emerald-600',
  badgeClassName = 'bg-emerald-50 text-emerald-700',
}) {
  const percentage = target > 0 ? Math.min(100, Math.round((consumed / target) * 100)) : 0
  const remaining = Math.max(0, target - consumed)

  return (
    <div className="rounded-xl border border-slate-100 bg-slate-50/60 p-4 transition-colors hover:bg-slate-50">
      <div className="mb-2.5 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-slate-900">{label}</span>
          <span className={cn('rounded-full px-2 py-0.5 text-[11px] font-semibold tabular-nums', badgeClassName)}>
            {percentage}%
          </span>
        </div>
        <span className="text-xs font-medium text-slate-500 tabular-nums">
          {remaining}{unit} remaining
        </span>
      </div>

      <Progress value={percentage} indicatorClassName={barClassName} className="h-2.5 bg-slate-200/70" />

      <div className="mt-2.5 flex items-center justify-between text-xs text-slate-500 tabular-nums">
        <span>
          Consumed: <strong className="font-semibold text-slate-800">{consumed}{unit}</strong>
        </span>
        <span>
          Target: <strong className="font-semibold text-slate-800">{target}{unit}</strong>
        </span>
      </div>
    </div>
  )
}

