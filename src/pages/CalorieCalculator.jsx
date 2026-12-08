import React, { useState } from 'react'
import { Activity, Flame, Scale, Target, TrendingDown, TrendingUp } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { StatCard } from '@/components/StatCard'
import { CALORIE_PRESETS_BY_ACTIVITY } from '@/data/dashboardData'
import { useApp } from '@/context/AppContext'
import { toast } from 'sonner'

const ACTIVITY_LEVELS = Object.keys(CALORIE_PRESETS_BY_ACTIVITY)
const FITNESS_GOALS = ['Lose Weight', 'Maintain Weight', 'Gain Weight']

export default function CalorieCalculator() {
  const { profile, setTargets } = useApp()
  const [activityLevel, setActivityLevel] = useState(profile.activityLevel || 'Moderately Active')
  const [fitnessGoal, setFitnessGoal] = useState(profile.fitnessGoal || 'Lose Weight')

  const preset = CALORIE_PRESETS_BY_ACTIVITY[activityLevel] || CALORIE_PRESETS_BY_ACTIVITY['Moderately Active']

  const recommendedTarget =
    fitnessGoal === 'Lose Weight'
      ? preset.deficit
      : fitnessGoal === 'Gain Weight'
        ? preset.surplus
        : preset.maintenance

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
              <Badge variant="soft">Phase 1 Sample Preview</Badge>
            </div>
            <CardDescription className="mt-1">
              Select your activity level and fitness goal to preview sample BMR, TDEE, and daily targets.
            </CardDescription>
          </div>

          <Button onClick={handleApplyTarget}>
            Apply {recommendedTarget.toLocaleString()} kcal Goal
          </Button>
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
          value={preset.bmr.toLocaleString()}
          unit="kcal/day"
          subtitle="Energy burned at complete rest"
          icon={Flame}
          accent="slate"
        />
        <StatCard
          title="TDEE (Total Daily Energy)"
          value={preset.tdee.toLocaleString()}
          unit="kcal/day"
          subtitle={`Adjusted for ${activityLevel}`}
          icon={Activity}
          accent="emerald"
        />
        <StatCard
          title="Maintenance Calories"
          value={preset.maintenance.toLocaleString()}
          unit="kcal/day"
          subtitle="Maintain current body weight"
          icon={Scale}
          accent="teal"
        />
        <StatCard
          title="Calorie Deficit Target"
          value={preset.deficit.toLocaleString()}
          unit="kcal/day"
          subtitle="Approx. -500 kcal/day fat loss pace"
          icon={TrendingDown}
          accent="emerald"
          className={fitnessGoal === 'Lose Weight' ? 'ring-2 ring-emerald-500/40' : ''}
        />
        <StatCard
          title="Calorie Surplus Target"
          value={preset.surplus.toLocaleString()}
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
            <span className="font-semibold text-slate-900">Phase 1 Note:</span> Placeholder
            metabolic estimates are displayed here for UI preview. Live Mifflin-St Jeor equation
            calculation and FastAPI persistence will connect in Phase 2.
          </div>
          <Badge variant="outline" className="w-fit bg-white">
            Profile: {profile.age}y • {profile.height}cm • {profile.currentWeight}kg
          </Badge>
        </CardContent>
      </Card>
    </div>
  )
}

