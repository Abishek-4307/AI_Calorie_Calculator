import React, { useCallback, useEffect, useState } from 'react'
import {
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Database,
  Info,
  Loader2,
  Plus,
  ScanLine,
  Search,
  Sparkles,
} from 'lucide-react'
import { toast } from 'sonner'
import { ImageUploader } from '@/components/ImageUploader'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select } from '@/components/ui/select'
import { MEAL_SECTIONS, useApp } from '@/context/AppContext'
import { api } from '@/services/api'

function mapScannerError(err) {
  if (!err?.response) {
    return 'Network error: unable to reach the AI Food Scanner backend.'
  }
  const status = err.response.status
  const detail = err.response.data?.detail
  if (status === 413) {
    return detail || 'Image file exceeds the maximum allowed size (5 MB).'
  }
  if (status === 400) {
    return detail || 'Invalid or unsupported food image.'
  }
  if (status === 503) {
    return (
      detail ||
      'AI recognition model is not loaded on the server yet. You can select a food manually below.'
    )
  }
  if (status === 401) {
    return 'Please sign in again to use the AI Food Scanner.'
  }
  return detail || 'Unable to analyze food image right now.'
}

export default function FoodScanner() {
  const { addFoodToMeal } = useApp()

  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)

  const [scannerStatus, setScannerStatus] = useState(null)
  const [supportedClasses, setSupportedClasses] = useState([])
  const [statusLoading, setStatusLoading] = useState(true)

  const [prediction, setPrediction] = useState(null)
  const [scanError, setScanError] = useState('')

  // Selected food from DB (auto-matched from AI or chosen manually)
  const [activeFood, setActiveFood] = useState(null)
  const [gramsInput, setGramsInput] = useState('')
  const [calculatedNutrition, setCalculatedNutrition] = useState(null)
  const [isCalculating, setIsCalculating] = useState(false)
  const [selectedMeal, setSelectedMeal] = useState('Lunch')

  // Manual search fallback
  const [showManualSearch, setShowManualSearch] = useState(false)
  const [manualQuery, setManualQuery] = useState('')
  const [manualResults, setManualResults] = useState([])
  const [manualSearching, setManualSearching] = useState(false)

  useEffect(() => {
    let active = true
    async function loadScannerMetadata() {
      setStatusLoading(true)
      try {
        const [statusData, classesData] = await Promise.all([
          api.getScannerStatus(),
          api.getScannerClasses(),
        ])
        if (!active) return
        setScannerStatus(statusData)
        setSupportedClasses(classesData?.classes || [])
      } catch {
        if (!active) return
        setScannerStatus(null)
      } finally {
        if (active) setStatusLoading(false)
      }
    }
    loadScannerMetadata()
    return () => {
      active = false
    }
  }, [])

  const applySelectedFood = useCallback(async (foodRecord) => {
    setActiveFood(foodRecord)
    if (!foodRecord) {
      setCalculatedNutrition(null)
      setGramsInput('')
      return
    }
    const defaultGrams = foodRecord.default_serving_size || 100
    setGramsInput(String(defaultGrams))
    setCalculatedNutrition({
      calories: foodRecord.calories,
      protein: foodRecord.protein,
      carbohydrates: foodRecord.carbohydrates,
      fat: foodRecord.fat,
      fiber: foodRecord.fiber,
      quantity_grams: defaultGrams,
    })
  }, [])

  const handleImageSelect = (dataUrl, file) => {
    setSelectedFile(file)
    setPreviewUrl(dataUrl)
    setPrediction(null)
    setScanError('')
    setActiveFood(null)
    setCalculatedNutrition(null)
    setUploadProgress(0)
  }

  const handleRemove = () => {
    setSelectedFile(null)
    setPreviewUrl('')
    setPrediction(null)
    setScanError('')
    setActiveFood(null)
    setCalculatedNutrition(null)
    setUploadProgress(0)
  }

  const handleAnalyze = async () => {
    if (!selectedFile) {
      toast.error('Please upload or capture a food photo first.')
      return
    }

    setIsAnalyzing(true)
    setUploadProgress(5)
    setScanError('')
    setPrediction(null)
    setActiveFood(null)
    setCalculatedNutrition(null)

    try {
      const response = await api.predictFoodImage(selectedFile, (pct) => setUploadProgress(pct))
      setUploadProgress(100)
      setPrediction(response)

      if (response.matched_food) {
        await applySelectedFood(response.matched_food)
        setShowManualSearch(false)
      } else {
        setShowManualSearch(true)
        setManualQuery(response.predicted_food || '')
      }

      if (response.low_confidence) {
        toast.warning(
          `Low confidence (${Math.round(response.confidence * 100)}%). Please verify the food manually.`
        )
      } else if (!response.database_match) {
        toast.info(`Identified "${response.predicted_food}". Select a matching item from the food database.`)
      } else {
        toast.success(
          `Identified ${response.predicted_food} (${Math.round(response.confidence * 100)}% confidence)`
        )
      }
    } catch (err) {
      const msg = mapScannerError(err)
      setScanError(msg)
      if (err?.response?.status === 503) {
        setShowManualSearch(true)
      }
      toast.error(msg)
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleManualSearch = async (queryText) => {
    const q = (queryText ?? manualQuery).trim()
    if (!q) {
      setManualResults([])
      return
    }
    setManualSearching(true)
    try {
      const res = await api.searchFoods({ q, page: 1, page_size: 12 })
      setManualResults(res?.foods || [])
    } catch {
      toast.error('Failed to search the food database.')
    } finally {
      setManualSearching(false)
    }
  }

  const handleRecalculateGrams = async (newGrams) => {
    if (!activeFood?.food_id) return
    const qty = Number(newGrams)
    if (!Number.isFinite(qty) || qty <= 0) {
      toast.error('Enter a valid quantity in grams (> 0).')
      return
    }
    setIsCalculating(true)
    try {
      const res = await api.calculateFoodNutrition({
        food_id: activeFood.food_id,
        quantity_grams: qty,
      })
      setCalculatedNutrition(res)
    } catch (err) {
      toast.error(err?.response?.data?.detail || 'Failed to compute nutrition for quantity.')
    } finally {
      setIsCalculating(false)
    }
  }

  const handleAddToDiary = async () => {
    if (!activeFood || !calculatedNutrition) return
    const qtyGrams = Number(calculatedNutrition.quantity_grams || gramsInput || 100)
    const baseGrams = activeFood.default_serving_size || 100
    const multiplier = Math.round((qtyGrams / baseGrams) * 100) / 100

    await addFoodToMeal(selectedMeal, {
      food_id: activeFood.food_id,
      name: activeFood.food_name,
      calories: calculatedNutrition.calories,
      protein: calculatedNutrition.protein,
      carbs: calculatedNutrition.carbohydrates,
      fat: calculatedNutrition.fat,
      fiber: calculatedNutrition.fiber,
      serving: `${qtyGrams} g`,
      quantityMultiplier: multiplier > 0 ? multiplier : 1,
    })
  }

  const modelLoaded = Boolean(scannerStatus?.model_loaded)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">AI Food Scanner</h1>
          <p className="text-sm text-slate-500">
            Upload or capture a meal photo for MobileNetV2 food classification and PostgreSQL nutrition lookup.
          </p>
        </div>

        {statusLoading ? (
          <Badge variant="outline" className="gap-1.5 px-3 py-1">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            Checking AI Model...
          </Badge>
        ) : modelLoaded ? (
          <Badge className="gap-1.5 bg-emerald-50 text-emerald-700 border-emerald-200 px-3 py-1">
            <CheckCircle2 className="h-3.5 w-3.5" />
            {scannerStatus.architecture} Ready ({scannerStatus.supported_class_count} classes)
          </Badge>
        ) : (
          <Badge variant="outline" className="gap-1.5 border-amber-200 bg-amber-50 text-amber-800 px-3 py-1">
            <AlertTriangle className="h-3.5 w-3.5" />
            Model Not Loaded
          </Badge>
        )}
      </div>

      {/* Model Readiness & Supported Classes Info */}
      <Card className={modelLoaded ? 'border-emerald-200 bg-emerald-50/40' : 'border-amber-200 bg-amber-50/50'}>
        <CardContent className="flex flex-col gap-3 p-4">
          <div className="flex items-start gap-3">
            <Cpu className={`mt-0.5 h-5 w-5 shrink-0 ${modelLoaded ? 'text-emerald-600' : 'text-amber-600'}`} />
            <div className="flex-1 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <p className="font-semibold text-slate-900">
                  {scannerStatus?.model_name || 'NutriPulse MobileNetV2 Food Classifier'}
                </p>
                {scannerStatus ? (
                  <span className="text-xs text-slate-500">
                    Confidence threshold: {Math.round((scannerStatus.confidence_threshold || 0.6) * 100)}%
                  </span>
                ) : null}
              </div>
              <p className="mt-0.5 text-slate-600">
                {scannerStatus?.status_message ||
                  'Checking server model availability. Uploaded images are validated, temporarily processed, and immediately deleted.'}
              </p>
            </div>
          </div>

          {supportedClasses.length > 0 ? (
            <div className="border-t border-slate-200/70 pt-2.5">
              <p className="mb-1.5 text-xs font-medium text-slate-600">
                Supported Model Classes ({supportedClasses.length}):
              </p>
              <div className="flex flex-wrap gap-1.5">
                {supportedClasses.map((cls) => (
                  <Badge key={cls} variant="outline" className="bg-white text-xs text-slate-700">
                    {cls}
                  </Badge>
                ))}
              </div>
            </div>
          ) : null}
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Upload & Camera Card */}
        <div className="lg:col-span-6 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <ScanLine className="h-4 w-4 text-emerald-600" />
                Upload or Capture Food Image
              </CardTitle>
              <CardDescription>
                Supports JPG, JPEG, PNG, and WEBP (max 5 MB). Images are deleted immediately after inference.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ImageUploader
                imagePreview={previewUrl}
                onImageSelect={handleImageSelect}
                onRemoveImage={handleRemove}
                onAnalyze={handleAnalyze}
                isAnalyzing={isAnalyzing}
                uploadProgress={uploadProgress}
              />
            </CardContent>
          </Card>

          {scanError ? (
            <Card className="border-rose-200 bg-rose-50/60">
              <CardContent className="flex items-start gap-3 p-4 text-sm text-rose-800">
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
                <div>
                  <p className="font-semibold">Scanner Notice</p>
                  <p className="mt-0.5">{scanError}</p>
                </div>
              </CardContent>
            </Card>
          ) : null}
        </div>

        {/* Right: AI Prediction + Nutrition Lookup */}
        <div className="lg:col-span-6 space-y-5">
          {prediction ? (
            <>
              <Card>
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between gap-2">
                    <CardTitle className="flex items-center gap-2 text-base">
                      <Sparkles className="h-4 w-4 text-emerald-600" />
                      AI Prediction Result
                    </CardTitle>
                    <Badge
                      variant={prediction.low_confidence ? 'outline' : 'default'}
                      className={
                        prediction.low_confidence
                          ? 'border-amber-300 bg-amber-50 text-amber-800'
                          : 'bg-emerald-600 text-white'
                      }
                    >
                      {Math.round(prediction.confidence * 100)}% Confidence
                    </Badge>
                  </div>
                  <CardDescription>
                    Inference time: {prediction.latency_ms} ms (confidence score is a probability estimate, not guaranteed accuracy)
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <div>
                      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                        Predicted Food
                      </p>
                      <p className="mt-0.5 text-xl font-bold text-slate-900">
                        {prediction.predicted_food}
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => setShowManualSearch((prev) => !prev)}
                    >
                      <Search className="h-3.5 w-3.5" />
                      {showManualSearch ? 'Hide Manual Search' : 'Choose Food Manually'}
                    </Button>
                  </div>

                  {prediction.low_confidence ? (
                    <div className="flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                      <p>{prediction.message}</p>
                    </div>
                  ) : !prediction.database_match ? (
                    <div className="flex items-start gap-2.5 rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
                      <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-600" />
                      <p>{prediction.message}</p>
                    </div>
                  ) : null}

                  {/* Top-5 Alternative Predictions */}
                  {prediction.alternatives?.length > 0 ? (
                    <div className="space-y-2">
                      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                        Alternative Predictions
                      </p>
                      <div className="space-y-2">
                        {prediction.alternatives.map((alt, idx) => {
                          const pct = Math.round(alt.confidence * 1000) / 10
                          return (
                            <div
                              key={`${alt.food_name}-${idx}`}
                              className="flex items-center gap-3 rounded-lg border border-slate-100 bg-white px-3 py-2 text-sm"
                            >
                              <span className="w-28 truncate font-medium text-slate-800">
                                {alt.food_name}
                              </span>
                              <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                                <div
                                  className="h-full rounded-full bg-emerald-500/80"
                                  style={{ width: `${Math.min(100, Math.max(pct, 1))}%` }}
                                />
                              </div>
                              <span className="w-12 text-right text-xs font-semibold text-slate-600">
                                {pct}%
                              </span>
                            </div>
                          )
                        })}
                      </div>
                    </div>
                  ) : null}
                </CardContent>
              </Card>

              {/* Suggested DB matches when exact name isn't matched */}
              {!prediction.database_match && prediction.suggested_foods?.length > 0 && !activeFood ? (
                <Card>
                  <CardHeader className="pb-2">
                    <CardTitle className="text-sm">Suggested Matches in Food Database</CardTitle>
                    <CardDescription>
                      Select the closest preparation to load verified nutritional estimates.
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="flex flex-wrap gap-2">
                    {prediction.suggested_foods.map((item) => (
                      <Button
                        key={item.food_id}
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => applySelectedFood(item)}
                      >
                        {item.food_name} ({item.calories} kcal / {item.default_serving_unit})
                      </Button>
                    ))}
                  </CardContent>
                </Card>
              ) : null}
            </>
          ) : (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Recognition & Nutrition Output</CardTitle>
                <CardDescription>
                  Upload or capture a food photo and click Analyze Food to see MobileNetV2 predictions and PostgreSQL nutrition data.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex h-48 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-6 text-center text-sm text-slate-500">
                  <Sparkles className="mb-2 h-6 w-6 text-slate-400" />
                  <p className="font-medium text-slate-700">No prediction run yet</p>
                  <p className="mt-1 text-xs text-slate-500">
                    Top-5 predictions, confidence percentages, and nutrition values appear here once you analyze an image.
                  </p>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Active Matched Food Nutrition Card */}
          {activeFood && calculatedNutrition ? (
            <Card className="border-emerald-200">
              <CardHeader className="pb-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Database className="h-4 w-4 text-emerald-600" />
                    Nutrition: {activeFood.food_name}
                  </CardTitle>
                  <Badge variant="outline">{activeFood.category}</Badge>
                </div>
                <CardDescription>
                  Approximate estimate from NutriPulse Food Database ({activeFood.preparation_method || activeFood.default_serving_unit}).
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-5 gap-2 text-center">
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <p className="text-[11px] font-medium text-slate-500">Calories</p>
                    <p className="mt-0.5 text-base font-bold text-slate-900">
                      {Math.round(calculatedNutrition.calories)}
                    </p>
                    <p className="text-[10px] text-slate-400">kcal</p>
                  </div>
                  <div className="rounded-lg bg-emerald-50/60 p-2.5">
                    <p className="text-[11px] font-medium text-slate-500">Protein</p>
                    <p className="mt-0.5 text-base font-bold text-emerald-700">
                      {calculatedNutrition.protein}g
                    </p>
                  </div>
                  <div className="rounded-lg bg-amber-50/60 p-2.5">
                    <p className="text-[11px] font-medium text-slate-500">Carbs</p>
                    <p className="mt-0.5 text-base font-bold text-amber-700">
                      {calculatedNutrition.carbohydrates}g
                    </p>
                  </div>
                  <div className="rounded-lg bg-sky-50/60 p-2.5">
                    <p className="text-[11px] font-medium text-slate-500">Fat</p>
                    <p className="mt-0.5 text-base font-bold text-sky-700">
                      {calculatedNutrition.fat}g
                    </p>
                  </div>
                  <div className="rounded-lg bg-purple-50/60 p-2.5">
                    <p className="text-[11px] font-medium text-slate-500">Fiber</p>
                    <p className="mt-0.5 text-base font-bold text-purple-700">
                      {calculatedNutrition.fiber}g
                    </p>
                  </div>
                </div>

                {/* Portion & Meal Logging */}
                <div className="grid gap-3 sm:grid-cols-3">
                  <div>
                    <Label htmlFor="scan-grams" className="text-xs">
                      Quantity (grams)
                    </Label>
                    <div className="mt-1 flex gap-1.5">
                      <Input
                        id="scan-grams"
                        type="number"
                        min="1"
                        max="5000"
                        value={gramsInput}
                        onChange={(e) => setGramsInput(e.target.value)}
                      />
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        disabled={isCalculating}
                        onClick={() => handleRecalculateGrams(gramsInput)}
                      >
                        {isCalculating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : 'Calc'}
                      </Button>
                    </div>
                  </div>

                  <div>
                    <Label htmlFor="scan-meal" className="text-xs">
                      Meal Section
                    </Label>
                    <Select
                      id="scan-meal"
                      className="mt-1"
                      value={selectedMeal}
                      onChange={(e) => setSelectedMeal(e.target.value)}
                    >
                      {MEAL_SECTIONS.map((m) => (
                        <option key={m} value={m}>
                          {m}
                        </option>
                      ))}
                    </Select>
                  </div>

                  <div className="flex items-end">
                    <Button type="button" className="w-full" onClick={handleAddToDiary}>
                      <Plus className="h-4 w-4" />
                      Add to Diary
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ) : null}

          {/* Manual Food Database Correction Search */}
          {showManualSearch ? (
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <Search className="h-4 w-4 text-emerald-600" />
                  Manual Food Database Lookup
                </CardTitle>
                <CardDescription>
                  Search our 139+ food database if the AI prediction is incorrect or unavailable.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex gap-2">
                  <Input
                    value={manualQuery}
                    onChange={(e) => setManualQuery(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') handleManualSearch(manualQuery)
                    }}
                    placeholder="Search food (e.g. Idli, Dosa, Grilled Chicken)..."
                  />
                  <Button
                    type="button"
                    variant="outline"
                    disabled={manualSearching}
                    onClick={() => handleManualSearch(manualQuery)}
                  >
                    {manualSearching ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Search'}
                  </Button>
                </div>

                {manualResults.length > 0 ? (
                  <div className="max-h-52 space-y-1.5 overflow-y-auto pr-1">
                    {manualResults.map((item) => (
                      <button
                        key={item.food_id}
                        type="button"
                        onClick={() => {
                          applySelectedFood(item)
                          setShowManualSearch(false)
                          toast.success(`Selected ${item.food_name} from food database.`)
                        }}
                        className="flex w-full items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-left text-sm transition-colors hover:border-emerald-300 hover:bg-emerald-50/50"
                      >
                        <div>
                          <p className="font-medium text-slate-900">{item.food_name}</p>
                          <p className="text-xs text-slate-500">
                            {item.category} · {item.default_serving_unit}
                          </p>
                        </div>
                        <span className="text-xs font-semibold text-emerald-700">
                          {Math.round(item.calories)} kcal
                        </span>
                      </button>
                    ))}
                  </div>
                ) : manualQuery && !manualSearching ? (
                  <p className="text-xs text-slate-500">
                    Click Search to look up matching entries in the food database.
                  </p>
                ) : null}
              </CardContent>
            </Card>
          ) : null}
        </div>
      </div>
    </div>
  )
}
