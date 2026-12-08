import React from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Bell, Menu, ScanLine } from 'lucide-react'
import { Avatar } from '@/components/ui/avatar'
import { Button } from '@/components/ui/button'
import { useApp } from '@/context/AppContext'
import { toast } from 'sonner'

const PAGE_TITLES = {
  '/dashboard': 'Dashboard',
  '/profile': 'My Profile',
  '/calorie-calculator': 'Calorie Calculator',
  '/nutrition-calculator': 'Nutrition Calculator',
  '/food-scanner': 'AI Food Scanner',
  '/food-database': 'Food Database',
  '/food-diary': 'Food Diary',
  '/progress-tracker': 'Progress Tracker',
  '/reports': 'Nutrition Reports',
  '/settings': 'Settings',
}

export function Navbar({ onOpenSidebar }) {
  const location = useLocation()
  const { profile } = useApp()
  const title = PAGE_TITLES[location.pathname] || 'NutriPulse'

  const initials = profile.fullName
    .split(' ')
    .map((n) => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200/80 bg-white/95 px-4 backdrop-blur-sm sm:px-6 lg:px-8">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenSidebar}
          className="rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 lg:hidden cursor-pointer"
          aria-label="Open menu"
        >
          <Menu className="h-5 w-5" />
        </button>
        <div>
          <h1 className="font-display text-lg font-semibold text-slate-900 sm:text-xl">
            {title}
          </h1>
        </div>
      </div>

      <div className="flex items-center gap-2.5 sm:gap-3">
        <Link to="/food-scanner">
          <Button variant="soft" size="sm" className="hidden sm:inline-flex">
            <ScanLine className="h-4 w-4" />
            Scan Food
          </Button>
        </Link>

        <button
          type="button"
          onClick={() => toast.info('You are right on track for today’s calorie goal!')}
          className="relative rounded-xl border border-slate-200 bg-white p-2 text-slate-600 transition-colors hover:bg-slate-50 hover:text-slate-900 cursor-pointer"
          aria-label="Notifications"
        >
          <Bell className="h-4 w-4" />
          <span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-emerald-600" />
        </button>

        <Link
          to="/profile"
          className="flex items-center gap-2.5 rounded-xl border border-slate-200/80 bg-slate-50/70 py-1 pl-1.5 pr-3 transition-colors hover:bg-slate-100"
        >
          <Avatar className="h-7 w-7 text-xs">{initials || 'NP'}</Avatar>
          <span className="hidden text-sm font-medium text-slate-700 sm:inline">
            {profile.fullName}
          </span>
        </Link>
      </div>
    </header>
  )
}

