import React, { useEffect, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { AlertCircle, Check, CheckCircle2, Edit3, Loader2, Save, User, X } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import { Avatar } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { useApp } from '@/context/AppContext'
import { useAuth } from '@/context/AuthContext'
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

export default function Profile() {
  const navigate = useNavigate()
  const location = useLocation()
  const { profile, setProfile } = useApp()
  const { user, profileCompleted, markProfileCompleted } = useAuth()

  const [savedProfile, setSavedProfile] = useState(profile)
  const [form, setForm] = useState(profile)
  const [isEditing, setIsEditing] = useState(!profileCompleted)
  const [errors, setErrors] = useState({})
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)

  useEffect(() => {
    let active = true
    api
      .getMyProfile()
      .then((data) => {
        if (!active) return
        const mapped = {
          fullName: data.name,
          email: user?.email || profile.email,
          age: data.age,
          gender: data.gender,
          height: data.height,
          currentWeight: data.current_weight,
          targetWeight: data.target_weight,
          activityLevel: data.activity_level,
          fitnessGoal: data.fitness_goal,
        }
        setSavedProfile(mapped)
        setForm(mapped)
        setProfile((prev) => ({ ...prev, ...mapped }))
        setIsEditing(false)
      })
      .catch(() => {
        if (!active) return
        setIsEditing(true)
        if (user) {
          const initial = {
            ...profile,
            fullName: user.full_name,
            email: user.email,
          }
          setSavedProfile(initial)
          setForm(initial)
        }
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => {
      active = false
    }
  }, [user?.user_id])

  const initials = (form.fullName || user?.full_name || 'NP')
    .split(' ')
    .map((n) => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  const handleCancel = () => {
    setForm(savedProfile)
    setErrors({})
    if (profileCompleted) {
      setIsEditing(false)
    }
  }

  const handleSubmit = async (e) => {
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

    const wasIncomplete = !profileCompleted
    setIsSaving(true)
    try {
      const response = await api.saveProfile({
        name: form.fullName,
        age: Number(form.age),
        gender: form.gender,
        height: Number(form.height),
        current_weight: Number(form.currentWeight),
        target_weight: Number(form.targetWeight),
        activity_level: form.activityLevel,
        fitness_goal: form.fitnessGoal,
      })

      const saved = response.profile
      const updated = {
        fullName: saved.name,
        email: user?.email || form.email,
        age: saved.age,
        gender: saved.gender,
        height: saved.height,
        currentWeight: saved.current_weight,
        targetWeight: saved.target_weight,
        activityLevel: saved.activity_level,
        fitnessGoal: saved.fitness_goal,
      }
      setSavedProfile(updated)
      setForm(updated)
      setProfile((prev) => ({ ...prev, ...updated }))
      markProfileCompleted(saved.name)
      setIsEditing(false)
      toast.success(response.message || 'Profile saved successfully!')

      if (wasIncomplete) {
        navigate('/dashboard', { replace: true })
      }
    } catch (err) {
      toast.error(err.message || 'Failed to save profile to server.')
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      {(!profileCompleted || location.state?.requireCompletion) && !profileCompleted && (
        <Card className="border-amber-200 bg-amber-50/70">
          <CardContent className="flex items-start gap-3 p-5">
            <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-amber-600" />
            <div>
              <p className="text-sm font-semibold text-amber-900">
                Complete your profile to unlock the Calorie Calculator
              </p>
              <p className="mt-0.5 text-xs text-amber-800">
                Enter your age, gender, height, weight, activity level, and fitness goal below,
                then click &ldquo;Save Changes&rdquo;.
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardContent className="flex flex-col items-start justify-between gap-4 p-6 sm:flex-row sm:items-center">
          <div className="flex items-center gap-4">
            <Avatar className="h-16 w-16 text-xl">{initials || 'NP'}</Avatar>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="font-display text-xl font-bold text-slate-900">{form.fullName}</h2>
                {profileCompleted ? (
                  <Badge variant="soft" className="gap-1">
                    <CheckCircle2 className="h-3 w-3" />
                    Profile Complete
                  </Badge>
                ) : (
                  <Badge variant="warning">Profile Incomplete</Badge>
                )}
              </div>
              <p className="text-sm text-slate-500">{form.email}</p>
              <div className="mt-2 flex flex-wrap gap-2">
                <Badge variant="outline">{form.fitnessGoal}</Badge>
                <Badge variant="outline">{form.activityLevel}</Badge>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-slate-50 px-4 py-3 text-sm">
              <p className="text-xs text-slate-500">Weight Target</p>
              <p className="font-display text-lg font-bold text-slate-900 tabular-nums">
                {form.currentWeight} kg → {form.targetWeight} kg
              </p>
            </div>

            {profileCompleted && !isEditing && (
              <Button type="button" variant="outline" onClick={() => setIsEditing(true)}>
                <Edit3 className="h-4 w-4" />
                Edit Profile
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <User className="h-5 w-5 text-emerald-600" />
              <CardTitle>Body Metrics & Fitness Preferences</CardTitle>
            </div>
            {profileCompleted && !isEditing && (
              <Badge variant="secondary">Read-only view</Badge>
            )}
          </div>
          <CardDescription>
            Keep your biometrics accurate so calorie and macronutrient recommendations stay
            tailored.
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
                  disabled={!isEditing}
                  value={form.age}
                  onChange={(e) => setForm({ ...form, age: e.target.value })}
                />
                {errors.age && <p className="text-xs text-red-600">{errors.age}</p>}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="profile-gender">Gender</Label>
                <Select
                  id="profile-gender"
                  disabled={!isEditing}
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
                  disabled={!isEditing}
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
                  disabled={!isEditing}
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
                  disabled={!isEditing}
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
                  disabled={!isEditing}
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
                      disabled={!isEditing}
                      onClick={() => isEditing && setForm({ ...form, fitnessGoal: goal })}
                      className={`flex items-center justify-between rounded-xl border px-4 py-3 text-left text-sm font-medium transition-all ${
                        !isEditing ? 'cursor-default opacity-80' : 'cursor-pointer'
                      } ${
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

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
              {isLoading ? (
                <span className="flex items-center gap-1.5 text-xs text-slate-500">
                  <Loader2 className="h-3.5 w-3.5 animate-spin text-emerald-600" />
                  Loading profile from PostgreSQL...
                </span>
              ) : (
                <span className="text-xs text-slate-400">
                  Status: {profileCompleted ? 'Completed & synced with PostgreSQL' : 'Incomplete'}
                </span>
              )}

              {isEditing ? (
                <div className="flex items-center gap-2">
                  {profileCompleted && (
                    <Button type="button" variant="outline" onClick={handleCancel}>
                      <X className="h-4 w-4" />
                      Cancel
                    </Button>
                  )}
                  <Button type="submit" size="lg" disabled={isSaving}>
                    {isSaving ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Saving...
                      </>
                    ) : (
                      <>
                        <Save className="h-4 w-4" />
                        Save Changes
                      </>
                    )}
                  </Button>
                </div>
              ) : (
                <Button type="button" variant="outline" onClick={() => setIsEditing(true)}>
                  <Edit3 className="h-4 w-4" />
                  Edit Profile
                </Button>
              )}
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
