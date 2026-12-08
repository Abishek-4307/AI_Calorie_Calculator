import React, { useCallback, useEffect, useState } from 'react'
import { Activity, Flame, Loader2, Scale, Target, TrendingDown, TrendingUp } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { StatCard } from '@/components/StatCard'
import { CALORIE_PRESETS_BY_ACTIVITY } from '@/data/dashboardData'
import { useApp } from '@/context/AppContext'
import { api } from '@/services/api'
import { toast } from 'sonner'

const ACTIVITY_LEVELS = Object.keys(CALORIE_PRESETS_BY_ACTIVITY)
const FITNESS_GOALS = ['Lose Weight', 'Maintain Weight', 'Gain Weight']

export default function CalorieCalculator() {
  const { profile, setTargets } = useApp()
  const [activityLevel, setActivityLevel] = useState(profile.activityLevel || 'Moderately Active')
  const [fitnessGoal, setFitnessGoal] = useState(profile.fitnessGoal || 'Lose Weight')
  const [isCalculating, setIsCalculating] = useState(false)
  const [calcData, setCalcData] = useState(null)

  const fallbackPreset =
    CALORIE_PRESETS_BY_ACTIVITY[activityLevel] || CALORIE_PRESETS_BY_ACTIVITY['Moderately Active']

  const runCalculation = useCallback(
    async (nextActivity, nextGoal, showToast = false) => {
      setIsCalculating(true)
      try {
        const res = await api.calculateCalories({
          age: Number(profile.age) || 28,
          gender: profile.gender || 'Male',
          height: Number(profile.height) || 176,
          weight: Number(profile.currentWeight) || 78,
          activity_level: nextActivity,
          fitness_goal: nextGoal,
        })
        setCalcData(res)
        if (showToast) {
          toast.success('Sample calorie calculation retrieved from FastAPI.')
        }
      } catch (err) {
        if (showToast) {
          toast.error(err.message || 'Unable to fetch calorie calculation.')
        }
      } finally {
        setIsCalculating(false)
      }
    },
    [profile.age, profile.gender, profile.height, profile.currentWeight]
  )

  useEffect(() => {
    runCalculation(activityLevel, fitnessGoal, false)
  }, [activityLevel, fitnessGoal, runCalculation])

  const bmr = calcData?.bmr ?? fallbackPreset.bmr
  const tdee = calcData?.tdee ?? fallbackPreset.tdee
  const maintenance = calcData?.maintenance_calories ?? fallbackPreset.maintenance
  const deficit = calcData?.calorie_deficit_target ?? fallbackPreset.deficit
  const surplus = calcData?.calorie_surplus_target ?? fallbackPreset.surplus
  const recommendedTarget =
    calcData?.recommended_calories ??
    (fitnessGoal === 'Lose Weight'
      ? deficit
      : fitnessGoal === 'Gain Weight'
        ? surplus
        : maintenance)

  const handleApplyTarget = () => {
    setTargets((prev) => ({
      ...prev,
      dailyCalories: recommendedTarget,
    }))
    toast.success(`Daily calorie goal updated to ${recommendedTarget.toLocaleString()} kcal!`)
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
          <div>
            <div className="flex items-center gap-2">
              <CardTitle>Calorie Requirement Calculator</CardTitle>
              <Badge variant="soft">Phase 2 API Preview</Badge>
              {isCalculating && <Loader2 className="h-4 w-4 animate-spin text-emerald-600" />}
            </div>
            <CardDescription className="mt-1">
              Select your activity level and fitness goal to fetch sample BMR, TDEE, and daily targets from FastAPI.
            </CardDescription>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="outline"
              onClick={() => runCalculation(activityLevel, fitnessGoal, true)}
              disabled={isCalculating}
            >
              Recalculate via API
            </Button>
            <Button onClick={handleApplyTarget}>
              Apply {recommendedTarget.toLocaleString()} kcal Goal
            </Button>
          </div>
        </CardHeader>

        <CardContent>
          <div className="grid gap-5 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="calc-activity">Activity Level</Label>
              <Select
                id="calc-activity"
                value={activityLevel}
                onChange={(e) => setActivityLevel(e.target.value)}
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
                value={fitnessGoal}
                onChange={(e) => setFitnessGoal(e.target.value)}
              >
                {FITNESS_GOALS.map((goal) => (
                  <option key={goal} value={goal}>
                    {goal}
                  </option>
                ))}
              </Select>
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <StatCard
          title="BMR (Basal Metabolic Rate)"
          value={bmr.toLocaleString()}
          unit="kcal/day"
          subtitle="Energy burned at complete rest"
          icon={Flame}
          accent="slate"
        />
        <StatCard
          title="TDEE (Total Daily Energy)"
          value={tdee.toLocaleString()}
          unit="kcal/day"
          subtitle={`Adjusted for ${activityLevel}`}
          icon={Activity}
          accent="emerald"
        />
        <StatCard
          title="Maintenance Calories"
          value={maintenance.toLocaleString()}
          unit="kcal/day"
          subtitle="Maintain current body weight"
          icon={Scale}
          accent="teal"
        />
        <StatCard
          title="Calorie Deficit Target"
          value={deficit.toLocaleString()}
          unit="kcal/day"
          subtitle="Approx. -500 kcal/day fat loss pace"
          icon={TrendingDown}
          accent="emerald"
          className={fitnessGoal === 'Lose Weight' ? 'ring-2 ring-emerald-500/40' : ''}
        />
        <StatCard
          title="Calorie Surplus Target"
          value={surplus.toLocaleString()}
          unit="kcal/day"
          subtitle="Approx. +300 kcal/day lean gain pace"
          icon={TrendingUp}
          accent="amber"
          className={fitnessGoal === 'Gain Weight' ? 'ring-2 ring-emerald-500/40' : ''}
        />
        <StatCard
          title="Recommended Target"
          value={recommendedTarget.toLocaleString()}
          unit="kcal/day"
          subtitle={`Based on "${fitnessGoal}"`}
          icon={Target}
          accent="emerald"
        />
      </div>

      <Card className="border-emerald-100 bg-emerald-50/40">
        <CardContent className="flex flex-col justify-between gap-3 p-5 sm:flex-row sm:items-center">
          <div className="text-sm text-slate-700">
            <span className="font-semibold text-slate-900">Backend Notice:</span>{' '}
            {calcData?.note ||
              'Sample calculation results returned for Phase 2. Actual calculation engine will be implemented in Phase 5.'}
          </div>
          <Badge variant="outline" className="w-fit bg-white">
            Profile: {profile.age}y • {profile.height}cm • {profile.currentWeight}kg
          </Badge>
        </CardContent>
      </Card>
    </div>
  )
}
