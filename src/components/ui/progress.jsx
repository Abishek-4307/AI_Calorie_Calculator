import * as React from 'react'
import { cn } from '@/lib/utils'

const Progress = React.forwardRef(({ className, indicatorClassName, value = 0, ...props }, ref) => {
  const clamped = Math.min(100, Math.max(0, Number(value) || 0))
  return (
    <div
      ref={ref}
      role="progressbar"
      aria-valuenow={clamped}
      aria-valuemin={0}
      aria-valuemax={100}
      className={cn('relative h-2.5 w-full overflow-hidden rounded-full bg-slate-100', className)}
      {...props}
    >
      <div
        className={cn('h-full rounded-full bg-emerald-600 transition-all duration-300', indicatorClassName)}
        style={{ width: `${clamped}%` }}
      />
    </div>
  )
})
Progress.displayName = 'Progress'

export { Progress }

