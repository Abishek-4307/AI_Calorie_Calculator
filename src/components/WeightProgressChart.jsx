import React from 'react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Scale } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

export function WeightProgressChart({ weightData }) {
  const hasRecords = Boolean(weightData?.has_records && weightData?.records?.length > 0)
  const records = weightData?.records || []

  return (
    <Card className="h-full">
      <CardHeader className="pb-2">
        <CardTitle className="flex items-center gap-2 text-base">
          <Scale className="h-4 w-4 text-emerald-600" />
          Weight Progress
        </CardTitle>
        <CardDescription>Tracked measurements from your weight history</CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {!hasRecords ? (
          <div className="flex h-56 items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-4 text-center text-xs text-slate-500">
            No weight records logged yet. Use &ldquo;Track Weight&rdquo; or Progress Tracker to log your weight.
          </div>
        ) : (
          <>
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
              <div className="rounded-lg bg-slate-50 p-2.5 text-center">
                <p className="text-[11px] text-slate-500">Starting</p>
                <p className="mt-0.5 text-sm font-bold text-slate-900 tabular-nums">
                  {weightData.starting_weight} kg
                </p>
              </div>
              <div className="rounded-lg bg-emerald-50/60 p-2.5 text-center">
                <p className="text-[11px] text-slate-500">Latest</p>
                <p className="mt-0.5 text-sm font-bold text-emerald-700 tabular-nums">
                  {weightData.latest_weight} kg
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-2.5 text-center">
                <p className="text-[11px] text-slate-500">Target</p>
                <p className="mt-0.5 text-sm font-bold text-slate-900 tabular-nums">
                  {weightData.target_weight != null ? `${weightData.target_weight} kg` : 'N/A'}
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-2.5 text-center">
                <p className="text-[11px] text-slate-500">Total Change</p>
                <p className="mt-0.5 text-sm font-bold text-slate-900 tabular-nums">
                  {weightData.total_weight_change > 0 ? '+' : ''}
                  {weightData.total_weight_change} kg
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-2.5 text-center">
                <p className="text-[11px] text-slate-500">To Target</p>
                <p className="mt-0.5 text-sm font-bold text-slate-900 tabular-nums">
                  {weightData.remaining_weight_difference != null
                    ? `${Math.abs(weightData.remaining_weight_difference)} kg`
                    : 'N/A'}
                </p>
              </div>
            </div>

            <div className="h-44">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={records} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis dataKey="date_label" tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <YAxis domain={['auto', 'auto']} tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <Tooltip formatter={(val) => [`${val} kg`, 'Weight']} />
                  {weightData.target_weight ? (
                    <ReferenceLine
                      y={weightData.target_weight}
                      stroke="#94a3b8"
                      strokeDasharray="4 4"
                    />
                  ) : null}
                  <Line
                    type="monotone"
                    dataKey="weight"
                    stroke="#059669"
                    strokeWidth={2.5}
                    dot={{ r: 3.5, fill: '#059669' }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  )
}

