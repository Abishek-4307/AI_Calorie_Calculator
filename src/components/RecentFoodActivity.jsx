import React from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Clock, ChevronLeft, ChevronRight } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'

export function RecentFoodActivity({ recentData, onPageChange }) {
  const entries = recentData?.entries || []
  const page = recentData?.page ?? 1
  const totalPages = recentData?.total_pages ?? 1
  const totalEntries = recentData?.total_entries ?? 0

  return (
    <Card className="h-full">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-3">
        <div>
          <CardTitle className="flex items-center gap-2 text-base">
            <Clock className="h-4 w-4 text-emerald-600" />
            Recent Food Activity
          </CardTitle>
          <CardDescription>
            Latest logged entries across your food diary ({totalEntries} total)
          </CardDescription>
        </div>
        <Link to="/food-diary">
          <Button variant="ghost" size="sm">
            View All
            <ArrowRight className="h-3.5 w-3.5" />
          </Button>
        </Link>
      </CardHeader>

      <CardContent className="space-y-3">
        {entries.length === 0 ? (
          <div className="flex h-44 items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 text-center text-xs text-slate-500">
            No food diary entries recorded yet. Log a meal or scan food to get started.
          </div>
        ) : (
          <>
            <ul className="divide-y divide-slate-100">
              {entries.map((item) => {
                const when = new Date(item.consumed_at).toLocaleString('en-US', {
                  month: 'short',
                  day: 'numeric',
                  hour: 'numeric',
                  minute: '2-digit',
                })
                return (
                  <li
                    key={item.entry_id}
                    className="flex items-center justify-between gap-3 py-2.5 first:pt-0 last:pb-0"
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <p className="truncate text-sm font-medium text-slate-900">
                          {item.food_name}
                        </p>
                        <Badge variant="outline" className="text-[10px] font-normal">
                          {item.meal_type === 'Evening Snacks' ? 'Snacks' : item.meal_type}
                        </Badge>
                      </div>
                      <p className="text-xs text-slate-500">
                        {item.quantity_grams} g · {when}
                      </p>
                    </div>
                    <span className="shrink-0 text-sm font-semibold text-slate-800 tabular-nums">
                      {Math.round(item.total_calories)} kcal
                    </span>
                  </li>
                )
              })}
            </ul>

            {totalPages > 1 ? (
              <div className="flex items-center justify-between border-t border-slate-100 pt-2 text-xs text-slate-500">
                <span>
                  Page {page} of {totalPages}
                </span>
                <div className="flex gap-1">
                  <Button
                    type="button"
                    variant="outline"
                    size="icon"
                    className="h-7 w-7"
                    disabled={page <= 1}
                    onClick={() => onPageChange(page - 1)}
                  >
                    <ChevronLeft className="h-3.5 w-3.5" />
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    size="icon"
                    className="h-7 w-7"
                    disabled={page >= totalPages}
                    onClick={() => onPageChange(page + 1)}
                  >
                    <ChevronRight className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            ) : null}
          </>
        )}
      </CardContent>
    </Card>
  )
}

