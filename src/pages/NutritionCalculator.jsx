import React, { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  Calculator,
  Check,
  Droplets,
  History,
  Info,
  Loader2,
  PieChart as PieChartIcon,
  Plus,
  RefreshCw,
  RotateCcw,
  Save,
  Search,
  Wheat,
} from 'lucide-react'
import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip, Legend } from 'recharts'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import { useApp } from '@/context/AppContext'
import { api } from '@/services/api'
import { toast } from 'sonner'

const COLORS = ['#16a34a', '#10b981', '#334155']

const MACRO_PLANS = [
  {
    id: 'Balanced Diet',
    label: 'Balanced Diet',
    desc: '25% Protein • 45% Carbs • 30% Fat',
    p: 25,
    c: 45,
    f: 30,
  },
  {
    id: 'High Protein',
    label: 'High Protein',
    desc: '35% Protein • 40% Carbs • 25% Fat',
    p: 35,
    c: 40,
    f: 25,
  },
  {
    id: 'Low Carb',
    label: 'Low Carb',
    desc: '30% Protein • 25% Carbs • 45% Fat',
    p: 30,
    c: 25,
    f: 45,
  },
  {
    id: 'Custom Distribution',
    label: 'Custom Distribution',
    desc: 'Configure your own % split',
    p: null,
    c: null,
    f: null,
  },
]

export default function NutritionCalculator() {
  const { setTargets } = useApp()

  const [summary, setSummary] = useState(null)
  const [history, setHistory] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [isLoggingWater, setIsLoggingWater] = useState(false)
  const [serverError, setServerError] = useState('')

  const [planType, setPlanType] = useState('Balanced Diet')
  const [customPcts, setCustomPcts] = useState({ protein: '25', carbs: '45', fat: '30' })
  const [proteinGPerKg, setProteinGPerKg] = useState('')
  const [fiberGrams, setFiberGrams] = useState('')
  const [waterLiters, setWaterLiters] = useState('')
  const [customWaterMl, setCustomWaterMl] = useState('300')
  const [formErrors, setFormErrors] = useState({})

  // Phase 7 Food Database lookup integration
  const [lookupQuery, setLookupQuery] = useState('')
  const [lookupFoods, setLookupFoods] = useState([])
  const [lookupFoodId, setLookupFoodId] = useState('')
  const [lookupGrams, setLookupGrams] = useState('150')
  const [lookupResult, setLookupResult] = useState(null)
  const [isLookingUp, setIsLookingUp] = useState(false)

  const applySummaryToState = useCallback(
    (data) => {
      setSummary(data)
      setPlanType(data.plan_type)
      setCustomPcts({
        protein: String(data.protein_percentage),
        carbs: String(data.carbohydrates_percentage),
        fat: String(data.fat_percentage),
      })
      setProteinGPerKg(String(data.protein_g_per_kg))
      setFiberGrams(String(data.fiber_grams))
      setWaterLiters(String(data.water_liters))

      setTargets((prev) => ({
        ...prev,
        dailyCalories: data.daily_calories,
        protein: data.protein_grams,
        carbs: data.carbohydrates_grams,
        fat: data.fat_grams,
        fiber: data.fiber_grams,
        waterLiters: data.water_liters,
        waterConsumedLiters: data.water_status?.water_consumed_liters ?? prev.waterConsumedLiters,
      }))
    },
    [setTargets]
  )

  const loadNutrition = useCallback(async () => {
    setIsLoading(true)
    setServerError('')
    try {
      const [sumRes, histRes] = await Promise.all([
        api.getNutritionSummary(),
        api.getNutritionHistory(8),
      ])
      applySummaryToState(sumRes)
      setHistory(histRes.history || [])
    } catch (err) {
      setServerError(err.message || 'Unable to load nutrition targets.')
    } finally {
      setIsLoading(false)
    }
  }, [applySummaryToState])

  useEffect(() => {
    loadNutrition()
  }, [loadNutrition])

  useEffect(() => {
    let active = true
    api
      .getFoods({ search: lookupQuery, page: 1, page_size: 20 })
      .then((res) => {
        if (!active) return
        const items = res.foods || []
        setLookupFoods(items)
        if (items.length > 0 && !items.some((f) => String(f.food_id) === String(lookupFoodId))) {
          setLookupFoodId(String(items[0].food_id))
        }
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [lookupQuery, lookupFoodId])

  const handleFoodLookupCalculate = async () => {
    const fid = Number(lookupFoodId)
    const grams = Number(lookupGrams)
    if (!fid || !grams || grams <= 0 || grams > 5000) {
      toast.error('Select a food and enter a valid quantity between 1 g and 5,000 g.')
      return
    }
    setIsLookingUp(true)
    try {
      const res = await api.calculateFoodNutrition({ food_id: fid, quantity_grams: grams })
      setLookupResult(res)
    } catch (err) {
      toast.error(err.message || 'Unable to calculate food nutrition.')
    } finally {
      setIsLookingUp(false)
    }
  }

  const buildPayload = (overridePlan = null, usePlanPresetsOnly = false) => {
    const activePlan = overridePlan || planType
    const payload = { plan_type: activePlan }

    if (activePlan === 'Custom Distribution') {
      payload.protein_percentage = Number(customPcts.protein)
      payload.carbohydrates_percentage = Number(customPcts.carbs)
      payload.fat_percentage = Number(customPcts.fat)
    }

    if (!usePlanPresetsOnly) {
      if (proteinGPerKg !== '' && activePlan !== 'Custom Distribution' && !overridePlan) {
        payload.protein_g_per_kg = Number(proteinGPerKg)
      }
      if (fiberGrams !== '' && !overridePlan) {
        payload.fiber_grams = Number(fiberGrams)
      }
      if (waterLiters !== '' && !overridePlan) {
        payload.water_liters = Number(waterLiters)
      }
    }
    return payload
  }

  const validateCustomForm = (overridePlan = null) => {
    const activePlan = overridePlan || planType
    const errs = {}

    if (activePlan === 'Custom Distribution') {
      const p = Number(customPcts.protein)
      const c = Number(customPcts.carbs)
      const f = Number(customPcts.fat)
      if ([p, c, f].some((v) => Number.isNaN(v) || v < 0)) {
        errs.macros = 'Macro percentages cannot be negative.'
      } else if (Math.abs(p + c + f - 100) > 0.05) {
        errs.macros = `Macro percentages must total 100% (currently ${(p + c + f).toFixed(1)}%).`
      }
    }

    if (!overridePlan && summary?.protein_recommended_range && proteinGPerKg !== '') {
      const gkg = Number(proteinGPerKg)
      const { min, max } = summary.protein_recommended_range
      if (Number.isNaN(gkg) || gkg < min || gkg > max) {
        errs.proteinGPerKg = `Recommended range for ${summary.fitness_goal}: ${min}–${max} g/kg.`
      }
    }

    if (!overridePlan && fiberGrams !== '') {
      const fib = Number(fiberGrams)
      if (Number.isNaN(fib) || fib < 10 || fib > 70) {
        errs.fiber = 'Fiber target must be between 10g and 70g.'
      }
    }

    if (!overridePlan && waterLiters !== '') {
      const wat = Number(waterLiters)
      if (Number.isNaN(wat) || wat < 1.0 || wat > 8.0) {
        errs.water = 'Water goal must be between 1.0 L and 8.0 L.'
      }
    }

    setFormErrors(errs)
    return Object.keys(errs).length === 0
  }

  const handleSelectPlan = async (plan) => {
    setPlanType(plan.id)
    setFormErrors({})

    if (plan.id === 'Custom Distribution') {
      return
    }

    setCustomPcts({ protein: String(plan.p), carbs: String(plan.c), fat: String(plan.f) })
    setIsSaving(true)
    try {
      const updated = await api.calculateNutrition({
        plan_type: plan.id,
        fiber_grams: fiberGrams ? Number(fiberGrams) : undefined,
        water_liters: waterLiters ? Number(waterLiters) : undefined,
      })
      applySummaryToState(updated)
      const histRes = await api.getNutritionHistory(8)
      setHistory(histRes.history || [])
      toast.success(`Switched to ${plan.label} (${updated.daily_calories.toLocaleString()} kcal).`)
    } catch (err) {
      toast.error(err.message || 'Unable to recalculate macro plan.')
    } finally {
      setIsSaving(false)
    }
  }

  const handleSavePreferences = async (e) => {
    e?.preventDefault()
    if (!validateCustomForm()) {
      toast.error('Please fix the validation errors before saving.')
      return
    }

    setIsSaving(true)
    try {
      const payload = buildPayload(null, false)
      const updated = await api.updateNutritionPreferences(payload)
      applySummaryToState(updated)
      const histRes = await api.getNutritionHistory(8)
      setHistory(histRes.history || [])
      toast.success('Nutrition preferences and macro targets saved!')
    } catch (err) {
      toast.error(err.message || 'Unable to save nutrition preferences.')
    } finally {
      setIsSaving(false)
    }
  }

  const handleSyncWithPhase5 = async () => {
    setIsSaving(true)
    try {
      const payload = buildPayload(planType, planType !== 'Custom Distribution')
      const updated = await api.calculateNutrition(payload)
      applySummaryToState(updated)
      const histRes = await api.getNutritionHistory(8)
      setHistory(histRes.history || [])
      toast.success(`Recalculated from Phase 5 calorie target (${updated.daily_calories} kcal).`)
    } catch (err) {
      toast.error(err.message || 'Sync with Phase 5 failed.')
    } finally {
      setIsSaving(false)
    }
  }

  const handleAddWater = async (amountMl) => {
    const ml = Number(amountMl)
    if (!ml || ml <= 0 || ml > 5000) {
      toast.error('Enter a valid water amount between 1 ml and 5,000 ml.')
      return
    }
    setIsLoggingWater(true)
    try {
      const waterStatus = await api.logWaterIntake({ amount_ml: ml })
      setSummary((prev) => (prev ? { ...prev, water_status: waterStatus } : prev))
      setTargets((prev) => ({
        ...prev,
        waterConsumedLiters: waterStatus.water_consumed_liters,
      }))
      toast.success(`Logged +${ml} ml of water!`)
    } catch (err) {
      toast.error(err.message || 'Unable to log water intake.')
    } finally {
      setIsLoggingWater(false)
    }
  }

  const handleResetWater = async () => {
    setIsLoggingWater(true)
    try {
      const waterStatus = await api.resetTodayWater()
      setSummary((prev) => (prev ? { ...prev, water_status: waterStatus } : prev))
      setTargets((prev) => ({ ...prev, waterConsumedLiters: 0 }))
      toast.info("Reset today's water intake.")
    } catch (err) {
      toast.error(err.message || 'Unable to reset water intake.')
    } finally {
      setIsLoggingWater(false)
    }
  }

  if (isLoading) {
    return (
      <div className="flex min-h-72 flex-col items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white p-10">
        <Loader2 className="h-8 w-8 animate-spin text-emerald-600" />
        <p className="text-sm text-slate-500">
          Loading Phase 5 calorie target &amp; nutrition plan...
        </p>
      </div>
    )
  }

  if (serverError && !summary) {
    return (
      <Card className="border-red-200 bg-red-50/70">
        <CardContent className="flex flex-col items-center gap-3 p-8 text-center">
          <AlertTriangle className="h-8 w-8 text-red-600" />
          <p className="font-semibold text-red-900">{serverError}</p>
          <Button onClick={loadNutrition} variant="outline">
            Retry
          </Button>
        </CardContent>
      </Card>
    )
  }

  const macroDistributionData = summary
    ? [
        {
          name: 'Protein',
          value: summary.protein_percentage,
          grams: summary.protein_grams,
          kcal: Math.round(summary.protein_grams * 4),
        },
        {
          name: 'Carbohydrates',
          value: summary.carbohydrates_percentage,
          grams: summary.carbohydrates_grams,
          kcal: Math.round(summary.carbohydrates_grams * 4),
        },
        {
          name: 'Fat',
          value: summary.fat_percentage,
          grams: summary.fat_grams,
          kcal: Math.round(summary.fat_grams * 9),
        },
      ]
    : []

  const waterStatus = summary?.water_status
  const pctTotal =
    Number(customPcts.protein || 0) +
    Number(customPcts.carbs || 0) +
    Number(customPcts.fat || 0)

  return (
    <div className="space-y-6">
      {/* Phase 5 Integration Banner */}
      <Card>
        <CardContent className="flex flex-col justify-between gap-4 p-5 sm:flex-row sm:items-center">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <PieChartIcon className="h-5 w-5 text-emerald-600" />
              <h2 className="font-display text-lg font-bold text-slate-900">
                Daily Nutrition &amp; Macronutrient Targets
              </h2>
              <Badge variant="soft">
                Linked to Phase 5: {summary.phase5_calorie_target.toLocaleString()} kcal/day
              </Badge>
              <Badge variant="outline">{summary.fitness_goal}</Badge>
            </div>
            <p className="text-xs text-slate-500">{summary.disclaimer}</p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Link to="/calorie-calculator">
              <Button variant="outline" size="sm">
                Adjust Calorie Target
              </Button>
            </Link>
            <Button
              size="sm"
              variant={summary.calorie_target_out_of_sync ? 'default' : 'soft'}
              onClick={handleSyncWithPhase5}
              disabled={isSaving}
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isSaving ? 'animate-spin' : ''}`} />
              Recalculate from Phase 5
            </Button>
          </div>
        </CardContent>
      </Card>

      {summary.calorie_target_out_of_sync && (
        <Card className="border-amber-200 bg-amber-50/70">
          <CardContent className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center">
            <div className="flex items-start gap-2.5 text-sm text-amber-900">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
              <span>
                Your Phase 5 calorie target is now{' '}
                <strong>{summary.phase5_calorie_target.toLocaleString()} kcal</strong> (saved
                macros used {summary.daily_calories.toLocaleString()} kcal). Click
                &ldquo;Recalculate from Phase 5&rdquo; to sync.
              </span>
            </div>
            <Button size="sm" onClick={handleSyncWithPhase5} disabled={isSaving}>
              Sync Now
            </Button>
          </CardContent>
        </Card>
      )}

      {/* 6 Nutrition Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <Card className="hover:shadow-sm">
          <CardContent className="p-5">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-slate-500">Daily Calories (Estimate)</p>
              <Badge variant="soft">Phase 5</Badge>
            </div>
            <div className="mt-2 flex items-baseline gap-1.5">
              <span className="font-display text-3xl font-bold text-slate-900 tabular-nums">
                {summary.daily_calories.toLocaleString()}
              </span>
              <span className="text-sm text-slate-500">kcal</span>
            </div>
            <p className="mt-2 text-xs text-slate-500">
              Macro sum: {summary.total_macro_calories.toLocaleString()} kcal/day
            </p>
          </CardContent>
        </Card>

        <Card className="hover:shadow-sm">
          <CardContent className="p-5">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-slate-500">Protein</p>
              <Badge variant="soft" className="tabular-nums">
                {summary.protein_percentage}% • {summary.protein_g_per_kg} g/kg
              </Badge>
            </div>
            <div className="mt-2 flex items-baseline gap-1.5">
              <span className="font-display text-3xl font-bold text-emerald-700 tabular-nums">
                {summary.protein_grams}
              </span>
              <span className="text-sm text-slate-500">g / day</span>
            </div>
            <p className="mt-2 text-xs text-slate-500">
              Recommended range: {summary.protein_recommended_range.min}–
              {summary.protein_recommended_range.max} g/kg
            </p>
          </CardContent>
        </Card>

        <Card className="hover:shadow-sm">
          <CardContent className="p-5">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-slate-500">Carbohydrates</p>
              <Badge variant="outline" className="tabular-nums">
                {summary.carbohydrates_percentage}%
              </Badge>
            </div>
            <div className="mt-2 flex items-baseline gap-1.5">
              <span className="font-display text-3xl font-bold text-slate-900 tabular-nums">
                {summary.carbohydrates_grams}
              </span>
              <span className="text-sm text-slate-500">g / day</span>
            </div>
            <p className="mt-2 text-xs text-slate-500">
              Remaining calories ÷ 4 ({Math.round(summary.carbohydrates_grams * 4)} kcal)
            </p>
          </CardContent>
        </Card>

        <Card className="hover:shadow-sm">
          <CardContent className="p-5">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-slate-500">Fat</p>
              <Badge variant="outline" className="tabular-nums">
                {summary.fat_percentage}%
              </Badge>
            </div>
            <div className="mt-2 flex items-baseline gap-1.5">
              <span className="font-display text-3xl font-bold text-slate-900 tabular-nums">
                {summary.fat_grams}
              </span>
              <span className="text-sm text-slate-500">g / day</span>
            </div>
            <p className="mt-2 text-xs text-slate-500">
              (Calories × {summary.fat_percentage}%) ÷ 9 ({Math.round(summary.fat_grams * 9)} kcal)
            </p>
          </CardContent>
        </Card>

        <Card className="hover:shadow-sm">
          <CardContent className="p-5">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-slate-500">Fiber</p>
              <Wheat className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-1.5">
              <span className="font-display text-3xl font-bold text-slate-900 tabular-nums">
                {summary.fiber_grams}
              </span>
              <span className="text-sm text-slate-500">g / day</span>
            </div>
            <p className="mt-2 text-xs text-slate-500">{summary.fiber_note}</p>
          </CardContent>
        </Card>

        <Card className="hover:shadow-sm">
          <CardContent className="p-5">
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-slate-500">Water Goal</p>
              <Droplets className="h-4 w-4 text-sky-600" />
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="font-display text-3xl font-bold text-slate-900 tabular-nums">
                {summary.water_liters}
              </span>
              <span className="text-sm text-slate-500">
                L ({summary.water_ml.toLocaleString()} ml)
              </span>
            </div>
            <p className="mt-2 text-xs text-slate-500">{summary.water_note}</p>
          </CardContent>
        </Card>
      </div>

      {/* Macro Distribution Selector & Custom Preferences */}
      <Card>
        <CardHeader>
          <CardTitle>Macro Distribution Plans &amp; Preferences</CardTitle>
          <CardDescription>
            Choose a preset split or customize percentages (must equal 100%) and protein/water/fiber
            targets.
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-6">
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {MACRO_PLANS.map((plan) => {
              const active = planType === plan.id
              return (
                <button
                  key={plan.id}
                  type="button"
                  onClick={() => handleSelectPlan(plan)}
                  disabled={isSaving}
                  className={`flex flex-col justify-between rounded-xl border p-4 text-left transition-all cursor-pointer ${
                    active
                      ? 'border-emerald-600 bg-emerald-50/70 shadow-2xs'
                      : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50'
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-display text-sm font-semibold text-slate-900">
                      {plan.label}
                    </span>
                    {active && <Check className="h-4 w-4 text-emerald-600" />}
                  </div>
                  <p className="mt-1.5 text-xs text-slate-500">{plan.desc}</p>
                </button>
              )
            })}
          </div>

          <form onSubmit={handleSavePreferences} className="space-y-5 rounded-2xl border border-slate-100 bg-slate-50/70 p-5">
            {planType === 'Custom Distribution' && (
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <Label className="text-xs font-semibold uppercase tracking-wider text-slate-600">
                    Custom Macro Percentages (Must Total 100%)
                  </Label>
                  <Badge
                    variant={Math.abs(pctTotal - 100) <= 0.05 ? 'soft' : 'destructive'}
                    className="tabular-nums"
                  >
                    Total: {pctTotal.toFixed(1)}%
                  </Badge>
                </div>

                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="custom-p-pct">Protein (%)</Label>
                    <Input
                      id="custom-p-pct"
                      type="number"
                      min="0"
                      max="100"
                      step="1"
                      value={customPcts.protein}
                      onChange={(e) => setCustomPcts({ ...customPcts, protein: e.target.value })}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="custom-c-pct">Carbohydrates (%)</Label>
                    <Input
                      id="custom-c-pct"
                      type="number"
                      min="0"
                      max="100"
                      step="1"
                      value={customPcts.carbs}
                      onChange={(e) => setCustomPcts({ ...customPcts, carbs: e.target.value })}
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="custom-f-pct">Fat (%)</Label>
                    <Input
                      id="custom-f-pct"
                      type="number"
                      min="0"
                      max="100"
                      step="1"
                      value={customPcts.fat}
                      onChange={(e) => setCustomPcts({ ...customPcts, fat: e.target.value })}
                    />
                  </div>
                </div>
                {formErrors.macros && <p className="text-xs text-red-600">{formErrors.macros}</p>}
              </div>
            )}

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-1.5">
                <Label htmlFor="pref-gkg">
                  Protein Target (g/kg • {summary.protein_recommended_range.min}–
                  {summary.protein_recommended_range.max})
                </Label>
                <Input
                  id="pref-gkg"
                  type="number"
                  step="0.1"
                  disabled={planType === 'Custom Distribution'}
                  value={proteinGPerKg}
                  onChange={(e) => setProteinGPerKg(e.target.value)}
                />
                {formErrors.proteinGPerKg && (
                  <p className="text-xs text-red-600">{formErrors.proteinGPerKg}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="pref-fiber">Fiber Target (g/day)</Label>
                <Input
                  id="pref-fiber"
                  type="number"
                  step="1"
                  min="10"
                  max="70"
                  value={fiberGrams}
                  onChange={(e) => setFiberGrams(e.target.value)}
                />
                {formErrors.fiber && <p className="text-xs text-red-600">{formErrors.fiber}</p>}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="pref-water">Water Goal (Liters/day)</Label>
                <Input
                  id="pref-water"
                  type="number"
                  step="0.1"
                  min="1.0"
                  max="8.0"
                  value={waterLiters}
                  onChange={(e) => setWaterLiters(e.target.value)}
                />
                {formErrors.water && <p className="text-xs text-red-600">{formErrors.water}</p>}
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200/70 pt-4">
              <span className="flex items-center gap-1.5 text-xs text-slate-500">
                <Info className="h-3.5 w-3.5 text-emerald-600" />
                Carbohydrates adjust automatically from remaining calories to keep totals aligned
                with {summary.daily_calories.toLocaleString()} kcal.
              </span>

              <Button type="submit" disabled={isSaving}>
                {isSaving ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Saving...
                  </>
                ) : (
                  <>
                    <Save className="h-4 w-4" />
                    Calculate &amp; Save Targets
                  </>
                )}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Donut Chart & Water Tracker */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-6">
          <CardHeader>
            <CardTitle>Macronutrient Calorie Split</CardTitle>
            <CardDescription>
              {summary.plan_type} • Protein (4 kcal/g), Carbs (4 kcal/g), Fat (9 kcal/g)
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={macroDistributionData}
                    cx="50%"
                    cy="50%"
                    innerRadius={58}
                    outerRadius={90}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {macroDistributionData.map((entry, idx) => (
                      <Cell key={entry.name} fill={COLORS[idx % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value, name, props) => [
                      `${value}% (${props.payload.grams}g • ${props.payload.kcal} kcal)`,
                      name,
                    ]}
                    contentStyle={{
                      borderRadius: '12px',
                      border: '1px solid #e2e8f0',
                      fontSize: '12px',
                    }}
                  />
                  <Legend verticalAlign="bottom" height={32} />
                </PieChart>
              </ResponsiveContainer>
            </div>

            <div className="grid grid-cols-3 gap-3">
              {macroDistributionData.map((m, idx) => (
                <div
                  key={m.name}
                  className="rounded-xl border border-slate-100 bg-slate-50/70 p-3 text-center"
                >
                  <div className="flex items-center justify-center gap-1.5">
                    <span
                      className="h-2.5 w-2.5 rounded-full"
                      style={{ backgroundColor: COLORS[idx] }}
                    />
                    <span className="text-xs font-medium text-slate-600">{m.name}</span>
                  </div>
                  <p className="mt-1 font-display text-lg font-bold text-slate-900 tabular-nums">
                    {m.grams}g
                  </p>
                  <p className="text-[11px] text-slate-500 tabular-nums">
                    {m.value}% • {m.kcal} kcal
                  </p>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Water Tracker */}
        <Card className="lg:col-span-6">
          <CardHeader className="flex flex-row items-center justify-between space-y-0">
            <div>
              <div className="flex items-center gap-2">
                <Droplets className="h-5 w-5 text-sky-600" />
                <CardTitle>Daily Water Tracker</CardTitle>
              </div>
              <CardDescription className="mt-1">
                Persisted in PostgreSQL • Varies with climate &amp; activity
              </CardDescription>
            </div>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              onClick={handleResetWater}
              disabled={isLoggingWater}
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Reset Today
            </Button>
          </CardHeader>

          <CardContent className="space-y-5">
            {waterStatus && (
              <>
                <div className="grid grid-cols-3 gap-3 text-center">
                  <div className="rounded-xl bg-sky-50/70 p-3.5">
                    <p className="text-xs text-sky-700">Consumed</p>
                    <p className="mt-1 font-display text-xl font-bold text-sky-900 tabular-nums">
                      {waterStatus.water_consumed_liters} L
                    </p>
                    <p className="text-[11px] text-sky-700 tabular-nums">
                      {waterStatus.water_consumed_ml.toLocaleString()} ml
                    </p>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-3.5">
                    <p className="text-xs text-slate-500">Remaining</p>
                    <p className="mt-1 font-display text-xl font-bold text-slate-900 tabular-nums">
                      {waterStatus.water_remaining_liters} L
                    </p>
                    <p className="text-[11px] text-slate-500 tabular-nums">
                      {waterStatus.water_remaining_ml.toLocaleString()} ml
                    </p>
                  </div>
                  <div className="rounded-xl bg-emerald-50/70 p-3.5">
                    <p className="text-xs text-emerald-700">Daily Goal</p>
                    <p className="mt-1 font-display text-xl font-bold text-emerald-900 tabular-nums">
                      {waterStatus.water_target_liters} L
                    </p>
                    <p className="text-[11px] text-emerald-700 tabular-nums">
                      {waterStatus.water_target_ml.toLocaleString()} ml
                    </p>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs font-medium text-slate-600">
                    <span>Hydration Progress</span>
                    <span className="tabular-nums">{waterStatus.progress_percentage}%</span>
                  </div>
                  <Progress
                    value={waterStatus.progress_percentage}
                    indicatorClassName="bg-sky-600"
                    className="h-3 bg-slate-100"
                  />
                </div>
              </>
            )}

            <div className="space-y-3 border-t border-slate-100 pt-4">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Quick Add Water Intake
              </p>
              <div className="flex flex-wrap gap-2">
                {[250, 500, 750].map((ml) => (
                  <Button
                    key={ml}
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => handleAddWater(ml)}
                    disabled={isLoggingWater}
                  >
                    <Plus className="h-3.5 w-3.5 text-sky-600" />
                    {ml} ml
                  </Button>
                ))}
              </div>

              <div className="flex items-center gap-2 pt-1">
                <Input
                  type="number"
                  min="50"
                  max="5000"
                  step="50"
                  value={customWaterMl}
                  onChange={(e) => setCustomWaterMl(e.target.value)}
                  placeholder="Custom ml"
                  aria-label="Custom water amount in ml"
                />
                <Button
                  type="button"
                  onClick={() => handleAddWater(customWaterMl)}
                  disabled={isLoggingWater}
                  className="shrink-0"
                >
                  <Plus className="h-4 w-4" />
                  Add Water
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Phase 7 Food Lookup Integration */}
      <Card>
        <CardHeader className="flex flex-col justify-between gap-2 sm:flex-row sm:items-center">
          <div>
            <div className="flex items-center gap-2">
              <Calculator className="h-5 w-5 text-emerald-600" />
              <CardTitle>Food Nutrition Lookup (Phase 7)</CardTitle>
            </div>
            <CardDescription className="mt-1">
              Look up any Indian or international food and preview how it fits your daily macro
              targets
            </CardDescription>
          </div>
          <Link to="/food-database">
            <Button variant="outline" size="sm">
              Browse Full Food Database
            </Button>
          </Link>
        </CardHeader>

        <CardContent className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-12">
            <div className="relative sm:col-span-4">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <Input
                placeholder="Filter foods (e.g., Idli, Chicken)..."
                value={lookupQuery}
                onChange={(e) => setLookupQuery(e.target.value)}
                className="pl-9"
              />
            </div>

            <div className="sm:col-span-4">
              <Select
                aria-label="Select food for lookup"
                value={lookupFoodId}
                onChange={(e) => setLookupFoodId(e.target.value)}
              >
                {lookupFoods.map((f) => (
                  <option key={f.food_id} value={String(f.food_id)}>
                    {f.food_name} ({f.calories_per_100g} kcal/100g)
                  </option>
                ))}
              </Select>
            </div>

            <div className="sm:col-span-2">
              <Input
                type="number"
                min="1"
                max="5000"
                step="10"
                value={lookupGrams}
                onChange={(e) => setLookupGrams(e.target.value)}
                aria-label="Quantity in grams"
                placeholder="Grams"
              />
            </div>

            <div className="sm:col-span-2">
              <Button
                type="button"
                className="w-full"
                onClick={handleFoodLookupCalculate}
                disabled={isLookingUp}
              >
                {isLookingUp ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Lookup'}
              </Button>
            </div>
          </div>

          {lookupResult && (
            <div className="grid gap-3 rounded-xl border border-emerald-100 bg-emerald-50/50 p-4 sm:grid-cols-5">
              <div>
                <p className="text-xs font-semibold text-slate-900">
                  {lookupResult.food_name} ({lookupResult.quantity_grams} g)
                </p>
                <p className="text-xs text-slate-500">
                  {lookupResult.calories} kcal (
                  {Math.round((lookupResult.calories / summary.daily_calories) * 100)}% of daily)
                </p>
              </div>
              <div className="text-xs">
                <span className="text-slate-500">Protein: </span>
                <strong className="text-emerald-700 tabular-nums">{lookupResult.protein} g</strong>
                <span className="block text-[11px] text-slate-400">
                  {Math.round((lookupResult.protein / summary.protein_grams) * 100)}% of target
                </span>
              </div>
              <div className="text-xs">
                <span className="text-slate-500">Carbs: </span>
                <strong className="text-slate-900 tabular-nums">
                  {lookupResult.carbohydrates} g
                </strong>
                <span className="block text-[11px] text-slate-400">
                  {Math.round((lookupResult.carbohydrates / summary.carbohydrates_grams) * 100)}%
                  of target
                </span>
              </div>
              <div className="text-xs">
                <span className="text-slate-500">Fat: </span>
                <strong className="text-slate-900 tabular-nums">{lookupResult.fat} g</strong>
                <span className="block text-[11px] text-slate-400">
                  {Math.round((lookupResult.fat / summary.fat_grams) * 100)}% of target
                </span>
              </div>
              <div className="text-xs">
                <span className="text-slate-500">Fiber: </span>
                <strong className="text-slate-900 tabular-nums">{lookupResult.fiber} g</strong>
                <span className="block text-[11px] text-slate-400">
                  {Math.round((lookupResult.fiber / summary.fiber_grams) * 100)}% of target
                </span>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Nutrition History */}
      {history.length > 0 && (
        <Card>
          <CardHeader>
            <div className="flex items-center gap-2">
              <History className="h-5 w-5 text-emerald-600" />
              <CardTitle>Nutrition Calculation History</CardTitle>
            </div>
            <CardDescription>Saved daily macro plans in PostgreSQL</CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-2.5">Plan</th>
                    <th className="px-4 py-2.5 text-right">Calories</th>
                    <th className="px-4 py-2.5 text-right">Protein</th>
                    <th className="px-4 py-2.5 text-right">Carbs</th>
                    <th className="px-4 py-2.5 text-right">Fat</th>
                    <th className="px-4 py-2.5 text-right">Fiber / Water</th>
                    <th className="px-5 py-2.5 text-right">Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {history.map((row) => (
                    <tr key={row.history_id} className="hover:bg-slate-50/70">
                      <td className="px-5 py-3 font-medium text-slate-900">
                        {row.plan_type}
                        <span className="ml-2 text-xs text-slate-400">({row.fitness_goal})</span>
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums">
                        {row.daily_calories} kcal
                      </td>
                      <td className="px-4 py-3 text-right font-semibold text-emerald-700 tabular-nums">
                        {row.protein_grams}g ({row.protein_percentage}%)
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums">
                        {row.carbohydrates_grams}g ({row.carbohydrates_percentage}%)
                      </td>
                      <td className="px-4 py-3 text-right tabular-nums">
                        {row.fat_grams}g ({row.fat_percentage}%)
                      </td>
                      <td className="px-4 py-3 text-right text-slate-600 tabular-nums">
                        {row.fiber_grams}g • {row.water_liters}L
                      </td>
                      <td className="px-5 py-3 text-right text-xs text-slate-500">
                        {new Date(row.calculated_at).toLocaleString()}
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
