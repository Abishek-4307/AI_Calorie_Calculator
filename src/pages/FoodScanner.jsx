import React, { useState } from 'react'
import { CheckCircle2, Edit3, Plus, ScanLine, Sparkles } from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import { Badge } from '@/components/ui/badge'
import { ImageUploader } from '@/components/ImageUploader'
import { SAMPLE_SCAN_RESULTS } from '@/data/sampleFoods'
import { MEAL_SECTIONS, useApp } from '@/context/AppContext'
import { toast } from 'sonner'

const DEMO_PLATE_SVG = `data:image/svg+xml;utf8,${encodeURIComponent(
  `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="450" viewBox="0 0 800 450">
    <rect width="800" height="450" fill="#f1f5f9"/>
    <circle cx="400" cy="225" r="155" fill="#ffffff" stroke="#cbd5e1" stroke-width="6"/>
    <circle cx="400" cy="225" r="128" fill="#f8fafc" stroke="#e2e8f0" stroke-width="2"/>
    <ellipse cx="345" cy="200" rx="58" ry="42" fill="#d97706" fill-opacity="0.85"/>
    <circle cx="465" cy="195" r="42" fill="#16a34a" fill-opacity="0.75"/>
    <circle cx="425" cy="280" r="48" fill="#eab308" fill-opacity="0.7"/>
    <text x="400" y="415" font-size="18" text-anchor="middle" fill="#475569" font-family="sans-serif">Sample Meal Preview — Grilled Chicken Quinoa Bowl</text>
  </svg>`
)}`

export default function FoodScanner() {
  const { addFoodToMeal } = useApp()
  const [imagePreview, setImagePreview] = useState(null)
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [scanIndex, setScanIndex] = useState(0)
  const [result, setResult] = useState(null)
  const [selectedMeal, setSelectedMeal] = useState('Lunch')

  const handleRemoveImage = () => {
    setImagePreview(null)
    setResult(null)
  }

  const handleAnalyze = () => {
    if (!imagePreview) {
      toast.error('Please upload or capture a meal image first.')
      return
    }
    setIsAnalyzing(true)
    setTimeout(() => {
      const sample = SAMPLE_SCAN_RESULTS[scanIndex % SAMPLE_SCAN_RESULTS.length]
      setResult({ ...sample })
      setScanIndex((prev) => prev + 1)
      setIsAnalyzing(false)
      toast.success('Sample AI nutrition estimate generated!')
    }, 600)
  }

  const handleLoadDemoPhoto = () => {
    setImagePreview(DEMO_PLATE_SVG)
    setResult(null)
    toast.info('Sample meal photo loaded. Click "Analyze Food" to view results.')
  }

  const handleAddResultToDiary = () => {
    if (!result) return
    if (!result.foodName.trim() || !result.quantity.trim()) {
      toast.error('Food name and estimated quantity cannot be empty.')
      return
    }

    addFoodToMeal(selectedMeal, {
      name: result.foodName.trim(),
      quantity: result.quantity.trim(),
      calories: result.calories,
      protein: result.protein,
      carbs: result.carbs,
      fat: result.fat,
    })
    toast.success(`Added "${result.foodName}" to ${selectedMeal}!`)
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
            <div>
              <div className="flex items-center gap-2">
                <ScanLine className="h-5 w-5 text-emerald-600" />
                <CardTitle>AI Meal Image Scanner</CardTitle>
              </div>
              <CardDescription className="mt-1">
                Upload a meal photo, drag and drop, or open your camera for instant nutrition
                breakdown.
              </CardDescription>
            </div>
            <Button type="button" variant="soft" size="sm" onClick={handleLoadDemoPhoto}>
              Load Sample Photo
            </Button>
          </CardHeader>

          <CardContent>
            <ImageUploader
              imagePreview={imagePreview}
              onImageSelect={(img) => {
                setImagePreview(img)
                setResult(null)
              }}
              onRemoveImage={handleRemoveImage}
              onAnalyze={handleAnalyze}
              isAnalyzing={isAnalyzing}
            />
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-emerald-600" />
                <CardTitle>Detected Nutrition</CardTitle>
              </div>
              {result && <Badge variant="soft">Sample AI Demo • {result.confidence}</Badge>}
            </div>
            <CardDescription>
              Review and edit the detected food name or quantity before adding to your diary.
            </CardDescription>
          </CardHeader>

          <CardContent>
            {!result ? (
              <div className="flex min-h-72 flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-slate-50/70 p-6 text-center">
                <ScanLine className="mb-3 h-10 w-10 text-slate-300" />
                <p className="font-medium text-slate-700">No analysis results yet</p>
                <p className="mt-1 max-w-xs text-xs text-slate-500">
                  Upload or capture a food image and click &ldquo;Analyze Food&rdquo; to preview
                  detected calories and macronutrients.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50/70 px-3.5 py-2.5 text-xs font-medium text-emerald-800">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                  Food detected! You can refine the name and quantity below.
                </div>

                <div className="space-y-3">
                  <div className="space-y-1.5">
                    <Label htmlFor="detected-name" className="flex items-center gap-1.5">
                      Detected Food Name
                      <Edit3 className="h-3 w-3 text-slate-400" />
                    </Label>
                    <Input
                      id="detected-name"
                      value={result.foodName}
                      onChange={(e) => setResult({ ...result, foodName: e.target.value })}
                    />
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="detected-qty" className="flex items-center gap-1.5">
                      Estimated Quantity
                      <Edit3 className="h-3 w-3 text-slate-400" />
                    </Label>
                    <Input
                      id="detected-qty"
                      value={result.quantity}
                      onChange={(e) => setResult({ ...result, quantity: e.target.value })}
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                    <p className="text-xs text-slate-500">Calories</p>
                    <p className="mt-0.5 font-display text-xl font-bold text-slate-900 tabular-nums">
                      {result.calories} <span className="text-xs font-medium text-slate-500">kcal</span>
                    </p>
                  </div>
                  <div className="rounded-xl border border-emerald-100 bg-emerald-50/60 p-3.5">
                    <p className="text-xs text-emerald-700">Protein</p>
                    <p className="mt-0.5 font-display text-xl font-bold text-emerald-800 tabular-nums">
                      {result.protein} <span className="text-xs font-medium text-emerald-600">g</span>
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                    <p className="text-xs text-slate-500">Carbohydrates</p>
                    <p className="mt-0.5 font-display text-xl font-bold text-slate-900 tabular-nums">
                      {result.carbs} <span className="text-xs font-medium text-slate-500">g</span>
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                    <p className="text-xs text-slate-500">Fat</p>
                    <p className="mt-0.5 font-display text-xl font-bold text-slate-900 tabular-nums">
                      {result.fat} <span className="text-xs font-medium text-slate-500">g</span>
                    </p>
                  </div>
                </div>

                <div className="flex items-end gap-2.5 border-t border-slate-100 pt-4">
                  <div className="flex-1 space-y-1.5">
                    <Label htmlFor="scan-meal">Log to Meal</Label>
                    <Select
                      id="scan-meal"
                      value={selectedMeal}
                      onChange={(e) => setSelectedMeal(e.target.value)}
                    >
                      {MEAL_SECTIONS.map((meal) => (
                        <option key={meal} value={meal}>
                          {meal}
                        </option>
                      ))}
                    </Select>
                  </div>
                  <Button type="button" onClick={handleAddResultToDiary}>
                    <Plus className="h-4 w-4" />
                    Add to Diary
                  </Button>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

