import * as React from 'react'
import { X } from 'lucide-react'
import { cn } from '@/lib/utils'

function Dialog({ open, onOpenChange, children }) {
  React.useEffect(() => {
    if (!open) return
    const handleKey = (e) => {
      if (e.key === 'Escape') onOpenChange?.(false)
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [open, onOpenChange])

  if (!open) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div
        className="fixed inset-0 bg-slate-900/40 backdrop-blur-[2px] transition-opacity"
        onClick={() => onOpenChange?.(false)}
      />
      <div className="relative z-10 w-full max-w-md">{children}</div>
    </div>
  )
}

function DialogContent({ className, children, onClose }) {
  return (
    <div
      role="dialog"
      aria-modal="true"
      className={cn(
        'relative rounded-2xl border border-slate-200 bg-white p-6 shadow-xl',
        className
      )}
    >
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          className="absolute right-4 top-4 rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600 cursor-pointer"
          aria-label="Close dialog"
        >
          <X className="h-4 w-4" />
        </button>
      )}
      {children}
    </div>
  )
}

function DialogHeader({ className, children }) {
  return <div className={cn('mb-4 space-y-1', className)}>{children}</div>
}

function DialogTitle({ className, children }) {
  return <h3 className={cn('text-lg font-semibold text-slate-900', className)}>{children}</h3>
}

function DialogDescription({ className, children }) {
  return <p className={cn('text-sm text-slate-500', className)}>{children}</p>
}

function DialogFooter({ className, children }) {
  return <div className={cn('mt-6 flex items-center justify-end gap-2', className)}>{children}</div>
}

export { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter }

