import * as React from 'react'
import { cn } from '@/lib/utils'

function Avatar({ className, children }) {
  return (
    <div
      className={cn(
        'relative flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-full bg-emerald-100 text-emerald-700 font-semibold text-sm',
        className
      )}
    >
      {children}
    </div>
  )
}

export { Avatar }

