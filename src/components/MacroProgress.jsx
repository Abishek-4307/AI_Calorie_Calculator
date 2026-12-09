import React from 'react'
import { Progress } from '@/components/ui/progress'
import { cn } from '@/lib/utils'

function fmtNum(n) {
  return Math.round((Number(n) || 0) * 10) / 10
}

export function MacroProgress({
  label,
  consumed,
  target,
  unit = 'g',
  barClassName = 'bg-emerald-600',
  badgeClassName = 'bg-emerald-50 text-emerald-700',
}) {
  const c = fmtNum(consumed)
  const t = fmtNum(target)
  const rawPct = t > 0 ? Math.round((c / t) * 100) : 0
  const barPct = Math.min(100, rawPct)
  const isOver = t > 0 && c > t
  const remaining = Math.max(0, fmtNum(t - c))
  const excess = Math.max(0, fmtNum(c - t))

  return (
    <div className="rounded-xl border border-slate-100 bg-slate-50/60 p-3.5 transition-colors hover:bg-slate-50">
      <div className="mb-2 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-slate-900">{label}</span>
          <span
            className={cn(
              'rounded-full px-2 py-0.5 text-[11px] font-semibold tabular-nums',
              isOver ? 'bg-rose-50 text-rose-700' : badgeClassName
            )}
          >
            {rawPct}%
          </span>
        </div>
        <span
          className={cn(
            'text-xs font-medium tabular-nums',
            isOver ? 'text-rose-600' : 'text-slate-500'
          )}
        >
          {isOver ? `+${excess}${unit} excess` : `${remaining}${unit} remaining`}
        </span>
      </div>

      <Progress
        value={barPct}
        indicatorClassName={isOver ? 'bg-rose-500' : barClassName}
        className="h-2.5 bg-slate-200/70"
      />

      <div className="mt-2 flex items-center justify-between text-xs text-slate-500 tabular-nums">
        <span>
          Consumed: <strong className="font-semibold text-slate-800">{c}{unit}</strong>
        </span>
        <span>
          Target: <strong className="font-semibold text-slate-800">{t}{unit}</strong>
        </span>
      </div>
    </div>
  )
}
