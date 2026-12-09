import React, { useCallback, useEffect, useState } from 'react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ReferenceLine,
} from 'recharts'
import {
  Activity,
  AlertTriangle,
  Calculator,
  CalendarClock,
  Flame,
  History,
  Info,
  Loader2,
  RotateCcw,
  Save,
  Scale,
  Target,
  TrendingDown,
  TrendingUp,
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Input } from '@/components/ui/input'
import { Select } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { StatCard } from '@/components/StatCard'
import { useApp } from '@/context/AppContext'
import { api } from '@/services/api'
import { toast } from 'sonner'

const ACTIVITY_LEVELS = [
  'Sedentary',
  'Lightly Active',
  'Moderately Active',
  'Very Active',
  'Extremely Active',
]

const FITNESS_GOALS = ['Lose Weight', 'Maintain Weight', 'Gain Weight']

export default function CalorieCalculator() {
  const { setTargets } = useApp()

  const [form, setForm] = useState({
    age: 28,
    gender: 'Male',
    height: 176,
    weight: 78.4,
    target_weight: 72.0,
    activity_level: 'Moderately Active',
    fitness_goal: 'Lose Weight',
    deficit_mode: 'kcal',
    deficit_value: 500,
    surplus_kcal: 300,
    weekly_rate_kg: 0.5,
    custom_bmr: '',
  })

  const [result, setResult] = useState(null)
  const [history, setHistory] = useState([])
  const [formErrors, setFormErrors] = useState({})
  const [serverError, setServerError] = useState('')
  const [isLoadingInitial, setIsLoadingInitial] = useState(true)
  const [isCalculating, setIsCalculating] = useState(false)
  const [isSavingPrefs, setIsSavingPrefs] = useState(false)

  const syncFromSummary = useCallback(async (showToast = false) => {
    setIsLoadingInitial(true)
    setServerError('')
    try {
      const [summary, histRes] = await Promise.all([
        api.getCalorieSummary(),
        api.getCalorieHistory(8),
      ])
      setResult(summary)
      setHistory(histRes.history || [])
      if (summary?.inputs) {
        setForm({
          age: summary.inputs.age,
          gender: summary.inputs.gender,
          height: summary.inputs.height,
          weight: summary.inputs.weight,
          target_weight: summary.inputs.target_weight,
          activity_level: summary.inputs.activity_level,
          fitness_goal: summary.inputs.fitness_goal,
          deficit_mode: summary.inputs.deficit_mode,
          deficit_value: summary.inputs.deficit_value,
          surplus_kcal: summary.inputs.surplus_kcal,
          weekly_rate_kg: summary.inputs.weekly_rate_kg,
          custom_bmr: summary.inputs.custom_bmr ?? '',
        })
      }
      if (showToast) {
        toast.info('Reset to your saved PostgreSQL profile and preferences.')
      }
    } catch (err) {
      setServerError(err.message || 'Unable to load calorie summary.')
      if (showToast) toast.error(err.message || 'Reset failed.')
    } finally {
      setIsLoadingInitial(false)
    }
  }, [])

  useEffect(() => {
    syncFromSummary(false)
  }, [syncFromSummary])

  const validateInputs = () => {
    const errs = {}
    const age = Number(form.age)
    const height = Number(form.height)
    const weight = Number(form.weight)
    const targetWeight = Number(form.target_weight)
    const deficitVal = Number(form.deficit_value)
    const surplusVal = Number(form.surplus_kcal)
    const weeklyRate = Number(form.weekly_rate_kg)

    if (!Number.isInteger(age) || age < 12 || age > 100) {
      errs.age = 'Age must be a whole number between 12 and 100.'
    }
    if (!height || height < 100 || height > 250) {
      errs.height = 'Height must be between 100 and 250 cm.'
    }
    if (!weight || weight < 25 || weight > 350) {
      errs.weight = 'Current weight must be between 25 and 350 kg.'
    }
    if (!targetWeight || targetWeight < 25 || targetWeight > 350) {
      errs.target_weight = 'Target weight must be between 25 and 350 kg.'
    }
    if (form.gender === 'Other') {
      const cBmr = Number(form.custom_bmr)
      if (!form.custom_bmr || !cBmr || cBmr < 800 || cBmr > 5000) {
        errs.custom_bmr =
          'Provide a clinician-informed or manual BMR estimate (800–5000 kcal/day) for Other gender.'
      }
    }
    if (form.deficit_mode === 'kcal') {
      if (!deficitVal || deficitVal < 150 || deficitVal > 750) {
        errs.deficit_value = 'Moderate fixed deficit must be between 150 and 750 kcal/day.'
      }
    } else if (!deficitVal || deficitVal < 5 || deficitVal > 25) {
      errs.deficit_value = 'Percentage deficit must be between 5% and 25%.'
    }

    if (!surplusVal || surplusVal < 100 || surplusVal > 500) {
      errs.surplus_kcal = 'Conservative surplus must be between 100 and 500 kcal/day.'
    }
    if (!weeklyRate || weeklyRate < 0.1 || weeklyRate > 1.0) {
      errs.weekly_rate_kg = 'Weekly rate must be between 0.1 and 1.0 kg/week.'
    }

    setFormErrors(errs)
    return Object.keys(errs).length === 0
  }

  const handleCalculate = async (e) => {
    e?.preventDefault()
    setServerError('')
    if (!validateInputs()) {
      toast.error('Please fix the highlighted input fields.')
      return
    }

    setIsCalculating(true)
    try {
      const payload = {
        age: Number(form.age),
        gender: form.gender,
        height: Number(form.height),
        weight: Number(form.weight),
        target_weight: Number(form.target_weight),
        activity_level: form.activity_level,
        fitness_goal: form.fitness_goal,
        deficit_mode: form.deficit_mode,
        deficit_value: Number(form.deficit_value),
        surplus_kcal: Number(form.surplus_kcal),
        weekly_rate_kg: Number(form.weekly_rate_kg),
        custom_bmr: form.gender === 'Other' && form.custom_bmr ? Number(form.custom_bmr) : null,
        save_history: true,
      }
      const res = await api.calculateCalories(payload)
      setResult(res)
      if (res.personalized_summary?.selected_calorie_target) {
        setTargets((prev) => ({
          ...prev,
          dailyCalories: res.personalized_summary.selected_calorie_target,
        }))
      }
      const histRes = await api.getCalorieHistory(8)
      setHistory(histRes.history || [])
      toast.success('Calorie estimates calculated successfully.')
    } catch (err) {
      setServerError(err.message || 'Calculation failed.')
      toast.error(err.message || 'Calculation failed.')
    } finally {
      setIsCalculating(false)
    }
  }

  const handleSavePreferences = async () => {
    setServerError('')
    if (!validateInputs()) return

    setIsSavingPrefs(true)
    try {
      const res = await api.updateCaloriePreferences({
        deficit_mode: form.deficit_mode,
        deficit_value: Number(form.deficit_value),
        surplus_kcal: Number(form.surplus_kcal),
        weekly_rate_kg: Number(form.weekly_rate_kg),
        custom_bmr: form.gender === 'Other' && form.custom_bmr ? Number(form.custom_bmr) : null,
      })
      toast.success(res.message || 'Calculator preferences saved.')
    } catch (err) {
      toast.error(err.message || 'Could not save preferences.')
    } finally {
      setIsSavingPrefs(false)
    }
  }

  const bmr = result?.bmr
  const tdee = result?.tdee
  const maintenance = result?.maintenance
  const deficit = result?.deficit
  const surplus = result?.surplus
  const weightGoal = result?.weight_goal
  const summary = result?.personalized_summary

  const deficitChartData = result
    ? [
        { name: 'Maintenance', calories: maintenance.maintenance_calories, fill: '#475569' },
        {
          name: 'Deficit Target',
          calories: deficit.daily_calorie_target ?? 0,
          fill: '#16a34a',
        },
      ]
    : []

  const surplusChartData = result
    ? [
        { name: 'Maintenance', calories: maintenance.maintenance_calories, fill: '#475569' },
        { name: 'Surplus Target', calories: surplus.daily_calorie_target, fill: '#0d9488' },
      ]
    : []

  const overviewChartData = result
    ? [
        { name: 'BMR', calories: bmr.bmr, fill: '#94a3b8' },
        ...(deficit.daily_calorie_target
          ? [{ name: 'Deficit', calories: deficit.daily_calorie_target, fill: '#10b981' }]
          : []),
        { name: 'Maintenance', calories: maintenance.maintenance_calories, fill: '#334155' },
        { name: 'Surplus', calories: surplus.daily_calorie_target, fill: '#0f766e' },
      ]
    : []

  return (
    <div className="space-y-6">
      {/* Controls & Temporary Overrides */}
      <Card>
        <CardHeader className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <Calculator className="h-5 w-5 text-emerald-600" />
              <CardTitle>Advanced Calorie Calculator</CardTitle>
              <Badge variant="soft">Mifflin-St Jeor &amp; TDEE</Badge>
              {result?.inputs?.using_overrides && (
                <Badge variant="warning">Temporary Override Active</Badge>
              )}
              {(isLoadingInitial || isCalculating) && (
                <Loader2 className="h-4 w-4 animate-spin text-emerald-600" />
              )}
            </div>
            <CardDescription className="mt-1">
              Pre-filled automatically from your saved PostgreSQL profile. Adjust values
              temporarily to compare targets without changing your saved profile.
            </CardDescription>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => syncFromSummary(true)}
              disabled={isLoadingInitial || isCalculating}
            >
              <RotateCcw className="h-4 w-4" />
              Reset
            </Button>
            <Button
              type="button"
              variant="soft"
              onClick={handleSavePreferences}
              disabled={isSavingPrefs || isLoadingInitial}
            >
              {isSavingPrefs ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Save className="h-4 w-4" />
              )}
              Save Preferences
            </Button>
            <Button type="button" onClick={handleCalculate} disabled={isCalculating}>
              {isCalculating ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Calculator className="h-4 w-4" />
              )}
              Calculate
            </Button>
          </div>
        </CardHeader>

        <CardContent>
          {serverError && (
            <div className="mb-4 flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 p-3.5 text-sm text-red-700">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{serverError}</span>
            </div>
          )}

          <form onSubmit={handleCalculate} className="space-y-5">
            {/* Primary Selectors */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="space-y-1.5">
                <Label htmlFor="calc-activity">Activity Level</Label>
                <Select
                  id="calc-activity"
                  value={form.activity_level}
                  onChange={(e) => setForm({ ...form, activity_level: e.target.value })}
                >
                  {ACTIVITY_LEVELS.map((level) => (
                    <option key={level} value={level}>
                      {level}
                    </option>
                  ))}
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="calc-goal">Fitness Goal</Label>
                <Select
                  id="calc-goal"
                  value={form.fitness_goal}
                  onChange={(e) => setForm({ ...form, fitness_goal: e.target.value })}
                >
                  {FITNESS_GOALS.map((goal) => (
                    <option key={goal} value={goal}>
                      {goal}
                    </option>
                  ))}
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="calc-deficit-mode">Deficit Adjustment</Label>
                <div className="flex gap-2">
                  <Select
                    id="calc-deficit-mode"
                    value={form.deficit_mode}
                    onChange={(e) => {
                      const mode = e.target.value
                      setForm({
                        ...form,
                        deficit_mode: mode,
                        deficit_value: mode === 'percent' ? 15 : 500,
                      })
                    }}
                    className="w-28 shrink-0"
                  >
                    <option value="kcal">kcal/day</option>
                    <option value="percent">% TDEE</option>
                  </Select>
                  <Input
                    type="number"
                    min={form.deficit_mode === 'percent' ? 5 : 150}
                    max={form.deficit_mode === 'percent' ? 25 : 750}
                    step={form.deficit_mode === 'percent' ? 1 : 25}
                    value={form.deficit_value}
                    onChange={(e) => setForm({ ...form, deficit_value: e.target.value })}
                    aria-label="Deficit value"
                  />
                </div>
                {formErrors.deficit_value && (
                  <p className="text-xs text-red-600">{formErrors.deficit_value}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="calc-surplus">Surplus Adjustment (kcal/day)</Label>
                <Input
                  id="calc-surplus"
                  type="number"
                  min={100}
                  max={500}
                  step={25}
                  value={form.surplus_kcal}
                  onChange={(e) => setForm({ ...form, surplus_kcal: e.target.value })}
                />
                {formErrors.surplus_kcal && (
                  <p className="text-xs text-red-600">{formErrors.surplus_kcal}</p>
                )}
              </div>
            </div>

            {/* Temporary Biometric Overrides */}
            <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
              <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
                Profile Biometrics &amp; Temporary Overrides (kg / cm)
              </p>
              <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
                <div className="space-y-1">
                  <Label htmlFor="ov-age">Age</Label>
                  <Input
                    id="ov-age"
                    type="number"
                    value={form.age}
                    onChange={(e) => setForm({ ...form, age: e.target.value })}
                  />
                  {formErrors.age && <p className="text-xs text-red-600">{formErrors.age}</p>}
                </div>

                <div className="space-y-1">
                  <Label htmlFor="ov-gender">Gender</Label>
                  <Select
                    id="ov-gender"
                    value={form.gender}
                    onChange={(e) => setForm({ ...form, gender: e.target.value })}
                  >
                    <option value="Male">Male</option>
                    <option value="Female">Female</option>
                    <option value="Other">Other</option>
                  </Select>
                </div>

                <div className="space-y-1">
                  <Label htmlFor="ov-height">Height (cm)</Label>
                  <Input
                    id="ov-height"
                    type="number"
                    step="0.5"
                    value={form.height}
                    onChange={(e) => setForm({ ...form, height: e.target.value })}
                  />
                  {formErrors.height && <p className="text-xs text-red-600">{formErrors.height}</p>}
                </div>

                <div className="space-y-1">
                  <Label htmlFor="ov-weight">Current (kg)</Label>
                  <Input
                    id="ov-weight"
                    type="number"
                    step="0.1"
                    value={form.weight}
                    onChange={(e) => setForm({ ...form, weight: e.target.value })}
                  />
                  {formErrors.weight && <p className="text-xs text-red-600">{formErrors.weight}</p>}
                </div>

                <div className="space-y-1">
                  <Label htmlFor="ov-target-weight">Target (kg)</Label>
                  <Input
                    id="ov-target-weight"
                    type="number"
                    step="0.1"
                    value={form.target_weight}
                    onChange={(e) => setForm({ ...form, target_weight: e.target.value })}
                  />
                  {formErrors.target_weight && (
                    <p className="text-xs text-red-600">{formErrors.target_weight}</p>
                  )}
                </div>

                <div className="space-y-1">
                  <Label htmlFor="ov-rate">Rate (kg/wk)</Label>
                  <Input
                    id="ov-rate"
                    type="number"
                    step="0.1"
                    min="0.1"
                    max="1.0"
                    value={form.weekly_rate_kg}
                    onChange={(e) => setForm({ ...form, weekly_rate_kg: e.target.value })}
                  />
                  {formErrors.weekly_rate_kg && (
                    <p className="text-xs text-red-600">{formErrors.weekly_rate_kg}</p>
                  )}
                </div>
              </div>

              {form.gender === 'Other' && (
                <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50/70 p-3.5">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <p className="text-xs text-amber-900">
                      The Mifflin-St Jeor equation only defines male/female constants. Enter a
                      clinician-informed or manual BMR estimate below instead of an arbitrary formula.
                    </p>
                    <div className="w-full sm:w-52 shrink-0">
                      <Input
                        type="number"
                        placeholder="Custom BMR (kcal/day)"
                        value={form.custom_bmr}
                        onChange={(e) => setForm({ ...form, custom_bmr: e.target.value })}
                        aria-label="Clinician-informed or manual BMR"
                      />
                    </div>
                  </div>
                  {formErrors.custom_bmr && (
                    <p className="mt-1.5 text-xs text-red-600">{formErrors.custom_bmr}</p>
                  )}
                </div>
              )}
            </div>
          </form>
        </CardContent>
      </Card>

      {result && (
        <>
          {/* 5 Required Calorie Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <StatCard
              title="BMR (Estimate)"
              value={bmr.bmr.toLocaleString()}
              unit="kcal/day"
              subtitle={bmr.equation}
              icon={Flame}
              accent="slate"
            />
            <StatCard
              title="TDEE (Estimate)"
              value={tdee.tdee.toLocaleString()}
              unit="kcal/day"
              subtitle={`Factor ×${tdee.activity_factor} (${tdee.activity_level})`}
              icon={Activity}
              accent="emerald"
            />
            <StatCard
              title="Maintenance Calories"
              value={maintenance.maintenance_calories.toLocaleString()}
              unit="kcal/day"
              subtitle="Estimated weight maintenance"
              icon={Scale}
              accent="teal"
              className={form.fitness_goal === 'Maintain Weight' ? 'ring-2 ring-emerald-500/40' : ''}
            />
            <StatCard
              title="Calorie Deficit Target"
              value={
                deficit.daily_calorie_target
                  ? deficit.daily_calorie_target.toLocaleString()
                  : 'Unsafe'
              }
              unit={deficit.daily_calorie_target ? 'kcal/day' : ''}
              subtitle={
                deficit.safe_target_established
                  ? `-${deficit.applied_deficit} kcal/day (Floor: ${deficit.safety_floor})`
                  : `Below ${deficit.safety_floor} kcal safety floor`
              }
              icon={TrendingDown}
              accent={deficit.safe_target_established ? 'emerald' : 'amber'}
              className={form.fitness_goal === 'Lose Weight' ? 'ring-2 ring-emerald-500/40' : ''}
            />
            <StatCard
              title="Calorie Surplus Target"
              value={surplus.daily_calorie_target.toLocaleString()}
              unit="kcal/day"
              subtitle={`+${surplus.selected_surplus} kcal/day conservative`}
              icon={TrendingUp}
              accent="teal"
              className={form.fitness_goal === 'Gain Weight' ? 'ring-2 ring-emerald-500/40' : ''}
            />
          </div>

          {deficit.warning && (
            <Card className="border-amber-200 bg-amber-50/70">
              <CardContent className="flex items-start gap-3 p-4 text-sm text-amber-900">
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
                <div>
                  <p className="font-semibold">Safety Threshold Notice</p>
                  <p className="mt-0.5 text-xs leading-relaxed text-amber-800">{deficit.warning}</p>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Personalized Results & Weight Goal Estimation */}
          <div className="grid gap-6 lg:grid-cols-12">
            <Card className="lg:col-span-7">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Target className="h-5 w-5 text-emerald-600" />
                    <CardTitle>Personalized Calorie Summary</CardTitle>
                  </div>
                  <Badge variant="soft">{summary.selected_fitness_goal}</Badge>
                </div>
                <CardDescription>
                  All figures are physiological estimates, not exact measurements.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid gap-3 sm:grid-cols-3">
                  <div className="rounded-xl bg-slate-50 p-4">
                    <p className="text-xs text-slate-500">Estimated Maintenance</p>
                    <p className="mt-1 font-display text-2xl font-bold text-slate-900 tabular-nums">
                      {summary.estimated_maintenance_calories.toLocaleString()}
                    </p>
                    <p className="text-[11px] text-slate-400">kcal/day</p>
                  </div>
                  <div className="rounded-xl bg-emerald-50 p-4">
                    <p className="text-xs text-emerald-700">Selected Calorie Target</p>
                    <p className="mt-1 font-display text-2xl font-bold text-emerald-800 tabular-nums">
                      {summary.selected_calorie_target
                        ? summary.selected_calorie_target.toLocaleString()
                        : 'Manual Review'}
                    </p>
                    <p className="text-[11px] text-emerald-600">kcal/day</p>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-4">
                    <p className="text-xs text-slate-500">Estimated Difference</p>
                    <p className="mt-1 font-display text-2xl font-bold text-slate-900 tabular-nums">
                      {summary.estimated_calorie_difference > 0
                        ? `+${summary.estimated_calorie_difference}`
                        : summary.estimated_calorie_difference}
                    </p>
                    <p className="text-[11px] text-slate-400">kcal vs maintenance</p>
                  </div>
                </div>

                <div className="flex items-start gap-2.5 rounded-xl border border-emerald-100 bg-emerald-50/40 p-4 text-sm text-slate-700">
                  <Info className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                  <p className="leading-relaxed">{summary.explanation}</p>
                </div>
              </CardContent>
            </Card>

            <Card className="lg:col-span-5">
              <CardHeader>
                <div className="flex items-center gap-2">
                  <CalendarClock className="h-5 w-5 text-emerald-600" />
                  <CardTitle>Weight Goal Estimation</CardTitle>
                </div>
                <CardDescription>
                  Approximate duration at {weightGoal.desired_weekly_change_kg} kg/week
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-3 gap-3 text-center">
                  <div className="rounded-xl bg-slate-50 p-3">
                    <p className="text-[11px] text-slate-500">Difference</p>
                    <p className="mt-1 font-display text-lg font-bold text-slate-900 tabular-nums">
                      {weightGoal.weight_difference_kg} kg
                    </p>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3">
                    <p className="text-[11px] text-slate-500">Direction</p>
                    <p className="mt-1 font-display text-lg font-bold capitalize text-emerald-700">
                      {weightGoal.direction}
                    </p>
                  </div>
                  <div className="rounded-xl bg-emerald-50 p-3">
                    <p className="text-[11px] text-emerald-700">Approx. Time</p>
                    <p className="mt-1 font-display text-lg font-bold text-emerald-800 tabular-nums">
                      {weightGoal.approximate_weeks} wks
                    </p>
                  </div>
                </div>
                <p className="text-xs leading-relaxed text-slate-500">{weightGoal.note}</p>
              </CardContent>
            </Card>
          </div>

          {/* 3 Recharts Calorie Visualizations */}
          <div className="grid gap-6 lg:grid-cols-3">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-base">Maintenance vs. Deficit</CardTitle>
                <CardDescription>Estimated daily intake comparison</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={deficitChartData} margin={{ top: 10, right: 8, left: -12, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                      <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 12 }} />
                      <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 12 }} />
                      <Tooltip formatter={(val) => [`${val} kcal/day`, 'Calories']} />
                      <Bar dataKey="calories" radius={[8, 8, 0, 0]} maxBarSize={52}>
                        {deficitChartData.map((entry) => (
                          <Cell key={entry.name} fill={entry.fill} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-base">Maintenance vs. Surplus</CardTitle>
                <CardDescription>Conservative lean gain comparison</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={surplusChartData} margin={{ top: 10, right: 8, left: -12, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                      <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 12 }} />
                      <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 12 }} />
                      <Tooltip formatter={(val) => [`${val} kcal/day`, 'Calories']} />
                      <Bar dataKey="calories" radius={[8, 8, 0, 0]} maxBarSize={52}>
                        {surplusChartData.map((entry) => (
                          <Cell key={entry.name} fill={entry.fill} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-base">Daily Calorie Target Spectrum</CardTitle>
                <CardDescription>
                  Selected goal: {summary.selected_calorie_target ?? 'N/A'} kcal/day
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={overviewChartData} margin={{ top: 10, right: 8, left: -12, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                      <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 12 }} />
                      <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 12 }} />
                      <Tooltip formatter={(val) => [`${val} kcal/day`, 'Estimate']} />
                      {summary.selected_calorie_target && (
                        <ReferenceLine
                          y={summary.selected_calorie_target}
                          stroke="#16a34a"
                          strokeDasharray="4 4"
                          strokeWidth={2}
                        />
                      )}
                      <Bar dataKey="calories" radius={[8, 8, 0, 0]} maxBarSize={42}>
                        {overviewChartData.map((entry) => (
                          <Cell key={entry.name} fill={entry.fill} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </CardContent>
            </Card>
          </div>
        </>
      )}

      {/* Calculation History */}
      {history.length > 0 && (
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <History className="h-5 w-5 text-emerald-600" />
              <CardTitle>Recent Calculation History</CardTitle>
            </div>
            <CardDescription>Stored in PostgreSQL for your account</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-2.5">Goal</th>
                    <th className="px-4 py-2.5">Activity</th>
                    <th className="px-4 py-2.5 text-right">BMR</th>
                    <th className="px-4 py-2.5 text-right">Maintenance</th>
                    <th className="px-4 py-2.5 text-right">Selected Target</th>
                    <th className="px-5 py-2.5 text-right">Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {history.map((item) => (
                    <tr key={item.history_id} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3 font-medium text-slate-900">{item.fitness_goal}</td>
                      <td className="px-4 py-3 text-slate-600">{item.activity_level}</td>
                      <td className="px-4 py-3 text-right tabular-nums">{item.bmr} kcal</td>
                      <td className="px-4 py-3 text-right tabular-nums">
                        {item.maintenance_calories} kcal
                      </td>
                      <td className="px-4 py-3 text-right font-semibold text-emerald-700 tabular-nums">
                        {item.selected_target ? `${item.selected_target} kcal` : 'Unsafe'}
                      </td>
                      <td className="px-5 py-3 text-right text-xs text-slate-500">
                        {new Date(item.calculated_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
