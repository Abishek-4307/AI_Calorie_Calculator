import React, { useState } from 'react'
import { Check, Save, User } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import { Avatar } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { useApp } from '@/context/AppContext'
import { toast } from 'sonner'

const ACTIVITY_LEVELS = [
  'Sedentary',
  'Lightly Active',
  'Moderately Active',
  'Very Active',
  'Extremely Active',
]

const FITNESS_GOALS = ['Lose Weight', 'Maintain Weight', 'Gain Weight']

export default function Profile() {
  const { profile, setProfile } = useApp()
  const [form, setForm] = useState(profile)
  const [errors, setErrors] = useState({})

  const initials = form.fullName
    .split(' ')
    .map((n) => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  const handleSubmit = (e) => {
    e.preventDefault()
    const nextErrors = {}

    if (!form.age || Number(form.age) < 12 || Number(form.age) > 100) {
      nextErrors.age = 'Age must be between 12 and 100.'
    }
    if (!form.height || Number(form.height) < 100 || Number(form.height) > 250) {
      nextErrors.height = 'Height must be between 100 and 250 cm.'
    }
    if (!form.currentWeight || Number(form.currentWeight) < 25 || Number(form.currentWeight) > 350) {
      nextErrors.currentWeight = 'Enter a valid current weight.'
    }
    if (!form.targetWeight || Number(form.targetWeight) < 25 || Number(form.targetWeight) > 350) {
      nextErrors.targetWeight = 'Enter a valid target weight.'
    }

    setErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    setProfile({
      ...form,
      age: Number(form.age),
      height: Number(form.height),
      currentWeight: Number(form.currentWeight),
      targetWeight: Number(form.targetWeight),
    })
    toast.success('Profile updated successfully!')
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Card>
        <CardContent className="flex flex-col items-start justify-between gap-4 p-6 sm:flex-row sm:items-center">
          <div className="flex items-center gap-4">
            <Avatar className="h-16 w-16 text-xl">{initials || 'NP'}</Avatar>
            <div>
              <h2 className="font-display text-xl font-bold text-slate-900">{form.fullName}</h2>
              <p className="text-sm text-slate-500">{form.email}</p>
              <div className="mt-2 flex flex-wrap gap-2">
                <Badge variant="soft">{form.fitnessGoal}</Badge>
                <Badge variant="outline">{form.activityLevel}</Badge>
              </div>
            </div>
          </div>
          <div className="rounded-xl bg-slate-50 px-4 py-3 text-sm">
            <p className="text-xs text-slate-500">Weight Target</p>
            <p className="font-display text-lg font-bold text-slate-900 tabular-nums">
              {form.currentWeight} kg → {form.targetWeight} kg
            </p>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <User className="h-5 w-5 text-emerald-600" />
            <CardTitle>Body Metrics & Fitness Preferences</CardTitle>
          </div>
          <CardDescription>
            Keep your biometrics accurate so calorie and macronutrient recommendations stay tailored.
          </CardDescription>
        </CardHeader>

        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-6">
            <div className="grid gap-5 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="profile-age">Age (years)</Label>
                <Input
                  id="profile-age"
                  type="number"
                  value={form.age}
                  onChange={(e) => setForm({ ...form, age: e.target.value })}
                />
                {errors.age && <p className="text-xs text-red-600">{errors.age}</p>}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="profile-gender">Gender</Label>
                <Select
                  id="profile-gender"
                  value={form.gender}
                  onChange={(e) => setForm({ ...form, gender: e.target.value })}
                >
                  <option value="Male">Male</option>
                  <option value="Female">Female</option>
                  <option value="Other">Other</option>
                </Select>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="profile-height">Height (cm)</Label>
                <Input
                  id="profile-height"
                  type="number"
                  value={form.height}
                  onChange={(e) => setForm({ ...form, height: e.target.value })}
                />
                {errors.height && <p className="text-xs text-red-600">{errors.height}</p>}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="profile-current-weight">Current Weight (kg)</Label>
                <Input
                  id="profile-current-weight"
                  type="number"
                  step="0.1"
                  value={form.currentWeight}
                  onChange={(e) => setForm({ ...form, currentWeight: e.target.value })}
                />
                {errors.currentWeight && (
                  <p className="text-xs text-red-600">{errors.currentWeight}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="profile-target-weight">Target Weight (kg)</Label>
                <Input
                  id="profile-target-weight"
                  type="number"
                  step="0.1"
                  value={form.targetWeight}
                  onChange={(e) => setForm({ ...form, targetWeight: e.target.value })}
                />
                {errors.targetWeight && (
                  <p className="text-xs text-red-600">{errors.targetWeight}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="profile-activity">Activity Level</Label>
                <Select
                  id="profile-activity"
                  value={form.activityLevel}
                  onChange={(e) => setForm({ ...form, activityLevel: e.target.value })}
                >
                  {ACTIVITY_LEVELS.map((level) => (
                    <option key={level} value={level}>
                      {level}
                    </option>
                  ))}
                </Select>
              </div>
            </div>

            <div className="space-y-2">
              <Label>Fitness Goal</Label>
              <div className="grid gap-3 sm:grid-cols-3">
                {FITNESS_GOALS.map((goal) => {
                  const active = form.fitnessGoal === goal
                  return (
                    <button
                      key={goal}
                      type="button"
                      onClick={() => setForm({ ...form, fitnessGoal: goal })}
                      className={`flex items-center justify-between rounded-xl border px-4 py-3 text-left text-sm font-medium transition-all cursor-pointer ${
                        active
                          ? 'border-emerald-600 bg-emerald-50 text-emerald-800 shadow-2xs'
                          : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                      }`}
                    >
                      <span>{goal}</span>
                      {active && <Check className="h-4 w-4 text-emerald-600" />}
                    </button>
                  )
                })}
              </div>
            </div>

            <div className="flex justify-end border-t border-slate-100 pt-4">
              <Button type="submit" size="lg">
                <Save className="h-4 w-4" />
                Save Profile
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}

