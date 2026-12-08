import React from 'react'
import { Card, CardContent } from '@/components/ui/card'
import { cn } from '@/lib/utils'

export function StatCard({
  title,
  value,
  unit = '',
  subtitle,
  icon: Icon,
  trend,
  accent = 'emerald',
  className,
}) {
  const accentStyles = {
    emerald: 'bg-emerald-50 text-emerald-600 border-emerald-100',
    slate: 'bg-slate-100 text-slate-700 border-slate-200',
    amber: 'bg-amber-50 text-amber-600 border-amber-100',
    teal: 'bg-teal-50 text-teal-600 border-teal-100',
  }

  return (
    <Card className={cn('hover:shadow-sm', className)}>
      <CardContent className="p-5 sm:p-6">
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1">
            <p className="text-sm font-medium text-slate-500">{title}</p>
            <div className="flex items-baseline gap-1.5">
              <span className="font-display text-2xl font-bold tracking-tight text-slate-900 tabular-nums sm:text-3xl">
                {value}
              </span>
              {unit && <span className="text-sm font-medium text-slate-500">{unit}</span>}
            </div>
          </div>

          {Icon && (
            <div
              className={cn(
                'flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border',
                accentStyles[accent] || accentStyles.emerald
              )}
            >
              <Icon className="h-5 w-5" />
            </div>
          )}
        </div>

        {(subtitle || trend) && (
          <div className="mt-3 flex items-center justify-between gap-2 text-xs">
            {subtitle && <span className="text-slate-500">{subtitle}</span>}
            {trend && (
              <span className="font-medium text-emerald-700">{trend}</span>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

