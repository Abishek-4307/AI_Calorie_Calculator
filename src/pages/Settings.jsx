import React, { useState } from 'react'
import { Bell, KeyRound, Loader2, Palette, Save, Shield, Sliders } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import { Switch } from '@/components/ui/switch'
import { useApp } from '@/context/AppContext'
import { useAuth } from '@/context/AuthContext'
import { toast } from 'sonner'

export default function Settings() {
  const { profile, setProfile, targets, setTargets, settings, setSettings } = useApp()
  const { changePassword } = useAuth()

  const [accountForm, setAccountForm] = useState({
    fullName: profile.fullName,
    email: profile.email,
  })

  const [passwordForm, setPasswordForm] = useState({
    currentPassword: '',
    newPassword: '',
    confirmNewPassword: '',
  })
  const [passwordErrors, setPasswordErrors] = useState({})
  const [isChangingPassword, setIsChangingPassword] = useState(false)

  const [dailyCalorieGoal, setDailyCalorieGoal] = useState(String(targets.dailyCalories))

  const handleSaveAccount = (e) => {
    e.preventDefault()
    if (!accountForm.fullName.trim() || !accountForm.email.includes('@')) {
      toast.error('Please enter a valid full name and email address.')
      return
    }
    setProfile((prev) => ({
      ...prev,
      fullName: accountForm.fullName.trim(),
      email: accountForm.email.trim(),
    }))
    toast.success('Account details updated!')
  }

  const handleChangePassword = async (e) => {
    e.preventDefault()
    const nextErrors = {}

    if (!passwordForm.currentPassword) {
      nextErrors.currentPassword = 'Current password is required.'
    }
    if (passwordForm.newPassword.length < 8) {
      nextErrors.newPassword = 'New password must be at least 8 characters.'
    } else if (
      !/[A-Z]/.test(passwordForm.newPassword) ||
      !/[a-z]/.test(passwordForm.newPassword) ||
      !/\d/.test(passwordForm.newPassword)
    ) {
      nextErrors.newPassword = 'Include uppercase, lowercase, and at least one number.'
    }
    if (passwordForm.newPassword !== passwordForm.confirmNewPassword) {
      nextErrors.confirmNewPassword = 'New passwords do not match.'
    }

    setPasswordErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    setIsChangingPassword(true)
    try {
      const res = await changePassword({
        current_password: passwordForm.currentPassword,
        new_password: passwordForm.newPassword,
        confirm_new_password: passwordForm.confirmNewPassword,
      })
      toast.success(res.message || 'Password updated successfully.')
      setPasswordForm({
        currentPassword: '',
        newPassword: '',
        confirmNewPassword: '',
      })
    } catch (err) {
      toast.error(err.message || 'Unable to update password.')
    } finally {
      setIsChangingPassword(false)
    }
  }

  const handleSavePreferences = (e) => {
    e.preventDefault()
    const kcal = Number(dailyCalorieGoal)
    if (!kcal || kcal < 1000 || kcal > 6000) {
      toast.error('Daily calorie goal should be between 1,000 and 6,000 kcal.')
      return
    }
    setTargets((prev) => ({ ...prev, dailyCalories: kcal }))
    toast.success('Profile & theme preferences updated!')
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      {/* Account Settings */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Shield className="h-5 w-5 text-emerald-600" />
            <CardTitle>Account Settings</CardTitle>
          </div>
          <CardDescription>Manage your display name and account email</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSaveAccount} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="settings-name">Full Name</Label>
                <Input
                  id="settings-name"
                  value={accountForm.fullName}
                  onChange={(e) => setAccountForm({ ...accountForm, fullName: e.target.value })}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="settings-email">Email Address</Label>
                <Input
                  id="settings-email"
                  type="email"
                  value={accountForm.email}
                  onChange={(e) => setAccountForm({ ...accountForm, email: e.target.value })}
                />
              </div>
            </div>
            <div className="flex justify-end">
              <Button type="submit">
                <Save className="h-4 w-4" />
                Save Account
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Change Password */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <KeyRound className="h-5 w-5 text-emerald-600" />
            <CardTitle>Change Password</CardTitle>
          </div>
          <CardDescription>
            Verify your current password and set a strong new password
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleChangePassword} className="space-y-4" noValidate>
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-1.5">
                <Label htmlFor="current-password">Current Password</Label>
                <Input
                  id="current-password"
                  type="password"
                  placeholder="••••••••"
                  value={passwordForm.currentPassword}
                  onChange={(e) =>
                    setPasswordForm({ ...passwordForm, currentPassword: e.target.value })
                  }
                />
                {passwordErrors.currentPassword && (
                  <p className="text-xs text-red-600">{passwordErrors.currentPassword}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="new-password">New Password</Label>
                <Input
                  id="new-password"
                  type="password"
                  placeholder="8+ chars, upper, lower & number"
                  value={passwordForm.newPassword}
                  onChange={(e) =>
                    setPasswordForm({ ...passwordForm, newPassword: e.target.value })
                  }
                />
                {passwordErrors.newPassword && (
                  <p className="text-xs text-red-600">{passwordErrors.newPassword}</p>
                )}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="confirm-new-password">Confirm New Password</Label>
                <Input
                  id="confirm-new-password"
                  type="password"
                  placeholder="Re-enter new password"
                  value={passwordForm.confirmNewPassword}
                  onChange={(e) =>
                    setPasswordForm({ ...passwordForm, confirmNewPassword: e.target.value })
                  }
                />
                {passwordErrors.confirmNewPassword && (
                  <p className="text-xs text-red-600">{passwordErrors.confirmNewPassword}</p>
                )}
              </div>
            </div>

            <div className="flex justify-end">
              <Button type="submit" disabled={isChangingPassword}>
                {isChangingPassword ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Updating...
                  </>
                ) : (
                  <>
                    <KeyRound className="h-4 w-4" />
                    Update Password
                  </>
                )}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Profile Preferences */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Sliders className="h-5 w-5 text-emerald-600" />
            <CardTitle>Profile Preferences</CardTitle>
          </div>
          <CardDescription>Customize measurement units and default calorie goals</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSavePreferences} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="settings-units">Measurement Units</Label>
                <Select
                  id="settings-units"
                  value={settings.unitSystem}
                  onChange={(e) => setSettings({ ...settings, unitSystem: e.target.value })}
                >
                  <option value="metric">Metric (kg, cm, kcal)</option>
                  <option value="imperial">Imperial (lbs, in, kcal)</option>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="settings-goal-kcal">Daily Calorie Target (kcal)</Label>
                <Input
                  id="settings-goal-kcal"
                  type="number"
                  value={dailyCalorieGoal}
                  onChange={(e) => setDailyCalorieGoal(e.target.value)}
                />
              </div>
            </div>
            <div className="flex justify-end">
              <Button type="submit" variant="soft">
                Update Preferences
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Notification Preferences */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Bell className="h-5 w-5 text-emerald-600" />
            <CardTitle>Notification Preferences</CardTitle>
          </div>
          <CardDescription>
            Choose which reminders and nutrition alerts you want to see
          </CardDescription>
        </CardHeader>
        <CardContent className="divide-y divide-slate-100">
          {[
            {
              key: 'mealReminders',
              title: 'Daily Meal Logging Reminders',
              desc: 'Gentle reminders for breakfast, lunch, and dinner check-ins',
            },
            {
              key: 'weeklySummary',
              title: 'Weekly Progress Digest',
              desc: 'Receive a summary of weekly average calories and weight trend',
            },
            {
              key: 'aiScanTips',
              title: 'AI Food Scanner Suggestions',
              desc: 'Display portion refinement tips when scanning meal images',
            },
            {
              key: 'goalMilestones',
              title: 'Goal Milestone Alerts',
              desc: 'Celebrate hitting protein targets and weight milestones',
            },
          ].map((item) => (
            <div
              key={item.key}
              className="flex items-center justify-between gap-4 py-4 first:pt-0 last:pb-0"
            >
              <div>
                <p className="text-sm font-medium text-slate-900">{item.title}</p>
                <p className="text-xs text-slate-500">{item.desc}</p>
              </div>
              <Switch
                checked={settings[item.key]}
                onCheckedChange={(checked) => {
                  setSettings({ ...settings, [item.key]: checked })
                  toast.success(`${item.title} ${checked ? 'enabled' : 'disabled'}`)
                }}
              />
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Theme Preferences */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Palette className="h-5 w-5 text-emerald-600" />
            <CardTitle>Theme Preferences</CardTitle>
          </div>
          <CardDescription>Configure visual appearance and layout density</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-3">
            {[
              { id: 'light', label: 'Clean Light (Default)' },
              { id: 'soft-grey', label: 'Soft Neutral Grey' },
              { id: 'system', label: 'System Preference' },
            ].map((themeOpt) => {
              const active = settings.theme === themeOpt.id
              return (
                <button
                  key={themeOpt.id}
                  type="button"
                  onClick={() => {
                    setSettings({ ...settings, theme: themeOpt.id })
                    toast.success(`Theme set to ${themeOpt.label}`)
                  }}
                  className={`rounded-xl border px-4 py-3 text-left text-sm font-medium transition-all cursor-pointer ${
                    active
                      ? 'border-emerald-600 bg-emerald-50 text-emerald-800'
                      : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  {themeOpt.label}
                </button>
              )
            })}
          </div>

          <div className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50/70 p-4">
            <div>
              <p className="text-sm font-medium text-slate-900">Compact Card Density</p>
              <p className="text-xs text-slate-500">Show tighter padding across dashboard tables</p>
            </div>
            <Switch
              checked={settings.compactMode}
              onCheckedChange={(checked) => {
                setSettings({ ...settings, compactMode: checked })
                toast.success(`Compact mode ${checked ? 'enabled' : 'disabled'}`)
              }}
            />
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
