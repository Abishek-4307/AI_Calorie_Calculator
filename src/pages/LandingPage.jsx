import React from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BarChart3,
  Camera,
  CheckCircle2,
  Flame,
  Leaf,
  PieChart,
  ScanLine,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingDown,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'

const FEATURES = [
  {
    icon: ScanLine,
    title: 'AI Food Image Recognition',
    description:
      'Snap or upload a photo of your plate to identify dishes, estimate portion sizes, and log calories in seconds.',
  },
  {
    icon: Target,
    title: 'Deficit & Maintenance Targets',
    description:
      'View BMR, TDEE, and tailored daily calorie targets whether your goal is fat loss, maintenance, or lean muscle gain.',
  },
  {
    icon: PieChart,
    title: 'Precision Macro Breakdown',
    description:
      'Monitor daily protein, carbohydrates, fat, fiber, and hydration targets with real-time remaining grams.',
  },
  {
    icon: BarChart3,
    title: 'Progress & Trend Analytics',
    description:
      'Visualize weekly weight trends, calorie consistency, and macronutrient adherence with clear charts.',
  },
]

const HOW_IT_WORKS = [
  {
    step: '01',
    title: 'Set Your Profile & Goal',
    description:
      'Enter your height, weight, activity level, and whether you want to lose, maintain, or gain weight.',
  },
  {
    step: '02',
    title: 'Scan or Log Your Meals',
    description:
      'Use the AI Food Scanner or search our categorized database of Indian and global foods to build your daily diary.',
  },
  {
    step: '03',
    title: 'Track Progress Consistently',
    description:
      'Follow clear daily remaining calories, log weekly weigh-ins, and review weekly or monthly nutrition reports.',
  },
]

const BENEFITS = [
  {
    icon: Flame,
    title: 'Eliminate Calorie Guesswork',
    description:
      'Understand true portion energy density so you stay in a sustainable calorie deficit without restrictive dieting.',
  },
  {
    icon: TrendingDown,
    title: 'Protect Lean Muscle Mass',
    description:
      'Hit optimal daily protein targets while cutting weight, preserving strength and metabolic health.',
  },
  {
    icon: ShieldCheck,
    title: 'Build Lasting Food Awareness',
    description:
      'Spot hidden fats and simple sugars across everyday meals and develop balanced long-term eating habits.',
  },
]

const CURRENT_YEAR = new Date().getFullYear()

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white text-slate-900">
      {/* Navigation Bar */}
      <header className="sticky top-0 z-40 border-b border-slate-100 bg-white/95 backdrop-blur-sm">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-600 text-white shadow-xs">
              <Leaf className="h-5 w-5" />
            </div>
            <span className="font-display text-xl font-bold tracking-tight text-slate-900">
              NutriPulse
            </span>
          </Link>

          <nav className="hidden items-center gap-8 text-sm font-medium text-slate-600 md:flex">
            <a href="#features" className="transition-colors hover:text-emerald-600">
              Features
            </a>
            <a href="#how-it-works" className="transition-colors hover:text-emerald-600">
              How It Works
            </a>
            <a href="#benefits" className="transition-colors hover:text-emerald-600">
              Benefits
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            <Link to="/login">
              <Button variant="ghost" size="sm">
                Sign In
              </Button>
            </Link>
            <Link to="/register">
              <Button size="sm">
                Get Started
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="border-b border-slate-100 bg-slate-50/60">
        <div className="mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 lg:grid-cols-2 lg:px-8 lg:py-24">
          <div className="space-y-6">
            <Badge variant="soft" className="gap-1.5 px-3 py-1 text-xs">
              <Sparkles className="h-3.5 w-3.5" />
              AI-Powered Calorie & Macro Intelligence
            </Badge>

            <h1 className="font-display text-4xl font-extrabold tracking-tight text-slate-900 sm:text-5xl lg:text-[3.25rem] lg:leading-[1.1]">
              Master your calorie deficit & nutrition with{' '}
              <span className="text-emerald-600">effortless clarity.</span>
            </h1>

            <p className="max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
              Calculate your daily calorie needs, track protein, carbs, and fats across every meal,
              and identify food items instantly using AI-powered meal image recognition.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link to="/register">
                <Button size="lg">
                  Get Started Free
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/dashboard">
                <Button variant="outline" size="lg">
                  Explore Live Dashboard
                </Button>
              </Link>
            </div>

            <div className="flex flex-wrap items-center gap-6 pt-3 text-sm text-slate-500">
              <span className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                BMR & TDEE calculators
              </span>
              <span className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                AI meal photo scanner
              </span>
              <span className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                Indian & global food database
              </span>
            </div>
          </div>

          {/* Clean Dashboard Preview Card */}
          <div className="relative">
            <Card className="border-slate-200 bg-white p-6 shadow-lg">
              <div className="flex items-center justify-between border-b border-slate-100 pb-4">
                <div>
                  <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
                    Daily Overview
                  </p>
                  <p className="font-display text-lg font-bold text-slate-900">
                    Today’s Nutrition Target
                  </p>
                </div>
                <Badge variant="soft">On Track</Badge>
              </div>

              <div className="mt-5 grid grid-cols-3 gap-3">
                <div className="rounded-xl bg-slate-50 p-3.5">
                  <p className="text-xs text-slate-500">Daily Goal</p>
                  <p className="mt-1 font-display text-xl font-bold text-slate-900 tabular-nums">
                    2,150
                  </p>
                  <p className="text-[11px] text-slate-400">kcal</p>
                </div>
                <div className="rounded-xl bg-emerald-50 p-3.5">
                  <p className="text-xs text-emerald-700">Consumed</p>
                  <p className="mt-1 font-display text-xl font-bold text-emerald-700 tabular-nums">
                    1,558
                  </p>
                  <p className="text-[11px] text-emerald-600">kcal</p>
                </div>
                <div className="rounded-xl bg-slate-50 p-3.5">
                  <p className="text-xs text-slate-500">Remaining</p>
                  <p className="mt-1 font-display text-xl font-bold text-slate-900 tabular-nums">
                    592
                  </p>
                  <p className="text-[11px] text-slate-400">kcal</p>
                </div>
              </div>

              <div className="mt-5 space-y-3">
                <div>
                  <div className="mb-1 flex justify-between text-xs font-medium">
                    <span className="text-slate-700">Protein</span>
                    <span className="text-slate-500 tabular-nums">116g / 150g</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                    <div className="h-full w-[77%] rounded-full bg-emerald-600" />
                  </div>
                </div>
                <div>
                  <div className="mb-1 flex justify-between text-xs font-medium">
                    <span className="text-slate-700">Carbohydrates</span>
                    <span className="text-slate-500 tabular-nums">172g / 220g</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                    <div className="h-full w-[78%] rounded-full bg-emerald-500" />
                  </div>
                </div>
                <div>
                  <div className="mb-1 flex justify-between text-xs font-medium">
                    <span className="text-slate-700">Healthy Fats</span>
                    <span className="text-slate-500 tabular-nums">48g / 68g</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                    <div className="h-full w-[70%] rounded-full bg-slate-700" />
                  </div>
                </div>
              </div>

              <div className="mt-5 flex items-center justify-between rounded-xl border border-emerald-100 bg-emerald-50/60 p-3.5">
                <div className="flex items-center gap-3">
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-600 text-white">
                    <Camera className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-xs font-semibold text-slate-900">
                      AI Food Scanner Ready
                    </p>
                    <p className="text-[11px] text-slate-500">
                      Instant plate detection & macro breakdown
                    </p>
                  </div>
                </div>
                <Link to="/food-scanner">
                  <Button size="sm" variant="soft">
                    Try Scan
                  </Button>
                </Link>
              </div>
            </Card>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <Badge variant="soft">Features</Badge>
          <h2 className="mt-3 font-display text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
            Everything needed for smarter daily nutrition
          </h2>
          <p className="mt-3 text-base text-slate-600">
            Designed for clarity and consistency—without clutter or guesswork.
          </p>
        </div>

        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map((feature) => {
            const Icon = feature.icon
            return (
              <Card key={feature.title} className="hover:border-emerald-200 hover:shadow-md">
                <CardContent className="p-6">
                  <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="font-display text-lg font-semibold text-slate-900">
                    {feature.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    {feature.description}
                  </p>
                </CardContent>
              </Card>
            )
          })}
        </div>
      </section>

      {/* How It Works Section */}
      <section id="how-it-works" className="border-y border-slate-100 bg-slate-50/70 py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <Badge variant="soft">How It Works</Badge>
            <h2 className="mt-3 font-display text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
              Three simple steps to stay on track
            </h2>
          </div>

          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {HOW_IT_WORKS.map((item) => (
              <Card key={item.step} className="bg-white">
                <CardContent className="p-6">
                  <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-600 font-display text-sm font-bold text-white">
                    {item.step}
                  </span>
                  <h3 className="mt-4 font-display text-lg font-semibold text-slate-900">
                    {item.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">
                    {item.description}
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Benefits Section */}
      <section id="benefits" className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <Badge variant="soft">Why Track Nutrition</Badge>
            <h2 className="mt-3 font-display text-3xl font-bold tracking-tight text-slate-900 sm:text-4xl">
              Sustainable results backed by daily awareness
            </h2>
            <p className="mt-4 text-base leading-relaxed text-slate-600">
              Whether you are targeting a steady fat-loss deficit, maintaining your physique, or
              fueling athletic performance, accurate calorie and macronutrient tracking keeps every
              week predictable.
            </p>
            <div className="mt-8">
              <Link to="/register">
                <Button size="lg">
                  Start Tracking Today
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
            </div>
          </div>

          <div className="space-y-4">
            {BENEFITS.map((benefit) => {
              const Icon = benefit.icon
              return (
                <Card key={benefit.title} className="hover:border-emerald-200">
                  <CardContent className="flex items-start gap-4 p-5">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
                      <Icon className="h-5 w-5" />
                    </div>
                    <div>
                      <h3 className="font-display text-base font-semibold text-slate-900">
                        {benefit.title}
                      </h3>
                      <p className="mt-1 text-sm text-slate-600">{benefit.description}</p>
                    </div>
                  </CardContent>
                </Card>
              )
            })}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-slate-50 py-10">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6 lg:px-8">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-600 text-white">
              <Leaf className="h-4 w-4" />
            </div>
            <span className="font-display text-base font-bold text-slate-900">NutriPulse</span>
          </div>

          <p className="text-sm text-slate-500">
            © {CURRENT_YEAR} NutriPulse. AI Calorie Deficit & Nutrition Tracking.
          </p>

          <div className="flex items-center gap-5 text-sm text-slate-600">
            <Link to="/login" className="hover:text-emerald-600">
              Sign In
            </Link>
            <Link to="/register" className="hover:text-emerald-600">
              Create Account
            </Link>
            <Link to="/dashboard" className="hover:text-emerald-600">
              Dashboard
            </Link>
          </div>
        </div>
      </footer>
    </div>
  )
}
