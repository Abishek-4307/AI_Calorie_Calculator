import React, { useCallback, useEffect, useState } from 'react'
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Cpu,
  Database,
  Eye,
  Info,
  Layers,
  Loader2,
  Plus,
  RotateCcw,
  Ruler,
  Scale,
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
  if (err?.isTimeout) {
    return 'Request timed out while waiting for the AI Food Scanner backend. Please try again.'
  }
  if (err?.isNetworkError || (!err?.status && !err?.response)) {
    return 'Network error: unable to reach the AI Food Scanner backend.'
  }
  const status = err.status ?? err.response?.status
  const detail = err.detail || err.message || err.response?.data?.detail
  if (status === 413) {
    return detail || 'Image file exceeds the maximum allowed size (5 MB).'
  }
  if (status === 400) {
    return detail || 'Invalid or unsupported food image.'
  }
  if (status === 503) {
    return (
      detail ||
      'AI classifier model is unavailable on the server. Select a food manually below to run portion estimation and nutrition calculation.'
    )
  }
  if (status === 401) {
    return 'Your session expired. Please sign in again to use the AI Food Scanner.'
  }
  return detail || 'Unable to analyze food image right now.'
}

function buildFallbackPresets(foodRecord) {
  const base = Number(foodRecord?.default_serving_size) > 0 ? Number(foodRecord.default_serving_size) : 150
  const small = Math.max(25, Math.round((base * 0.75) / 5) * 5)
  const med = Math.max(35, Math.round(base / 5) * 5)
  const large = Math.max(med + 25, Math.round((base * 1.5) / 5) * 5)
  return [
    { label: 'Small', grams: small },
    { label: 'Medium', grams: med },
    { label: 'Large', grams: large },
  ]
}

export default function FoodScanner() {
  const { addFoodToMeal } = useApp()

  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState('')
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)

  const [scannerStatus, setScannerStatus] = useState(null)
  const [portionStatus, setPortionStatus] = useState(null)
  const [supportedClasses, setSupportedClasses] = useState([])
  const [statusLoading, setStatusLoading] = useState(true)
  const [statusError, setStatusError] = useState('')

  // Phase 9 Calibration & Depth Options
  const [referenceObject, setReferenceObject] = useState('none')
  const [referenceKnownCm, setReferenceKnownCm] = useState('')
  const [estimatedDepthCm, setEstimatedDepthCm] = useState('')
  const [showOverlay, setShowOverlay] = useState(true)

  const [analysisResult, setAnalysisResult] = useState(null)
  const [selectedPredictionName, setSelectedPredictionName] = useState('')
  const [isFoodConfirmed, setIsFoodConfirmed] = useState(false)
  const [portionNotice, setPortionNotice] = useState('')
  const [scanError, setScanError] = useState('')

  // Selected food from DB + Portion nutrition state
  const [activeFood, setActiveFood] = useState(null)
  const [gramsInput, setGramsInput] = useState('')
  const [quantitySource, setQuantitySource] = useState('ai_estimated')
  const [portionPresets, setPortionPresets] = useState([])
  const [calculatedNutrition, setCalculatedNutrition] = useState(null)
  const [isCalculating, setIsCalculating] = useState(false)
  const [isAddingToDiary, setIsAddingToDiary] = useState(false)
  const [addedDiaryKey, setAddedDiaryKey] = useState('')
  const [selectedMeal, setSelectedMeal] = useState('Lunch')

  // Manual search fallback / override
  const [showManualSearch, setShowManualSearch] = useState(false)
  const [manualQuery, setManualQuery] = useState('')
  const [manualResults, setManualResults] = useState([])
  const [manualSearching, setManualSearching] = useState(false)

  useEffect(() => {
    let active = true
    async function loadScannerMetadata() {
      setStatusLoading(true)
      setStatusError('')
      try {
        const [statusRes, classesRes, portionRes] = await Promise.allSettled([
          api.getScannerStatus(),
          api.getScannerClasses(),
          api.getPortionStatus(),
        ])
        if (!active) return
        if (statusRes.status === 'fulfilled') {
          setScannerStatus(statusRes.value)
        } else {
          setScannerStatus(null)
          setStatusError(mapScannerError(statusRes.reason))
        }
        setSupportedClasses(
          classesRes.status === 'fulfilled' ? classesRes.value?.classes || [] : []
        )
        setPortionStatus(portionRes.status === 'fulfilled' ? portionRes.value : null)
      } finally {
        if (active) setStatusLoading(false)
      }
    }
    loadScannerMetadata()
    return () => {
      active = false
    }
  }, [])

  const applyManualFoodSelection = useCallback((foodRecord, customGrams = null, sourceLabel = 'user_confirmed') => {
    setActiveFood(foodRecord)
    setAddedDiaryKey('')
    if (!foodRecord) {
      setCalculatedNutrition(null)
      setGramsInput('')
      setPortionPresets([])
      setIsFoodConfirmed(false)
      return
    }
    const presets = buildFallbackPresets(foodRecord)
    setPortionPresets(presets)
    const defaultGrams = customGrams || foodRecord.default_serving_size || 100
    setGramsInput(String(defaultGrams))
    setQuantitySource(sourceLabel)
    setIsFoodConfirmed(true)

    const factor = defaultGrams / 100
    setCalculatedNutrition({
      calories: Math.round((foodRecord.calories_per_100g ?? foodRecord.calories) * factor * 10) / 10,
      protein: Math.round((foodRecord.protein_per_100g ?? foodRecord.protein) * factor * 10) / 10,
      carbohydrates:
        Math.round((foodRecord.carbohydrates_per_100g ?? foodRecord.carbohydrates) * factor * 10) / 10,
      fat: Math.round((foodRecord.fat_per_100g ?? foodRecord.fat) * factor * 10) / 10,
      fiber: Math.round((foodRecord.fiber_per_100g ?? foodRecord.fiber) * factor * 10) / 10,
      quantity_grams: defaultGrams,
      is_estimate: true,
    })
  }, [])

  const handleImageSelect = (dataUrl, file) => {
    setSelectedFile(file)
    setPreviewUrl(dataUrl)
    setAnalysisResult(null)
    setSelectedPredictionName('')
    setIsFoodConfirmed(false)
    setPortionNotice('')
    setScanError('')
    setActiveFood(null)
    setCalculatedNutrition(null)
    setPortionPresets([])
    setAddedDiaryKey('')
    setUploadProgress(0)
  }

  const handleRemove = () => {
    setSelectedFile(null)
    setPreviewUrl('')
    setAnalysisResult(null)
    setSelectedPredictionName('')
    setIsFoodConfirmed(false)
    setPortionNotice('')
    setScanError('')
    setActiveFood(null)
    setCalculatedNutrition(null)
    setPortionPresets([])
    setAddedDiaryKey('')
    setUploadProgress(0)
  }

  const handleRecalculatePortion = async (newGrams, sourceType = 'user_confirmed', explicitFoodId = null) => {
    const targetFoodId = explicitFoodId ?? activeFood?.food_id
    if (!targetFoodId) return
    const qty = Number(newGrams)
    if (!Number.isFinite(qty) || qty <= 0 || qty > 5000) {
      toast.error('Enter a valid quantity in grams (1 to 5000 g).')
      return
    }
    setIsCalculating(true)
    try {
      const res = await api.recalculatePortion({
        food_id: targetFoodId,
        quantity_grams: qty,
        quantity_source: sourceType,
      })
      setGramsInput(String(res.quantity_grams))
      setQuantitySource(res.quantity_source)
      setCalculatedNutrition(res)
      setAddedDiaryKey('')
      if (sourceType === 'user_confirmed' || sourceType === 'preset') {
        toast.success(`Updated nutrition for ${res.quantity_grams} g of ${res.food_name}.`)
      }
    } catch (err) {
      toast.error(err?.message || 'Failed to recalculate nutrition for portion.')
    } finally {
      setIsCalculating(false)
    }
  }

  const runPortionAnalysis = async (overrideFood = null, overrideFoodName = '') => {
    if (!selectedFile) {
      toast.error('Please upload or capture a food photo first.')
      return
    }
    if (isAnalyzing) return

    setIsAnalyzing(true)
    setUploadProgress(5)
    setScanError('')
    setPortionNotice('')
    setAddedDiaryKey('')

    try {
      const calibrationOptions = {
        reference_object: referenceObject,
        reference_known_cm: referenceKnownCm ? Number(referenceKnownCm) : undefined,
        estimated_depth_cm: estimatedDepthCm ? Number(estimatedDepthCm) : undefined,
      }

      // Override flow: user clicked one of the Top-5 predictions or chose a food from manual search.
      if (overrideFood?.food_id || overrideFoodName) {
        const confirmedLabel = overrideFood?.food_name || overrideFoodName
        const portionOpts = {
          ...calibrationOptions,
          ...(overrideFood?.food_id ? { confirmed_food_id: overrideFood.food_id } : {}),
          ...(overrideFoodName ? { confirmed_food_name: overrideFoodName } : {}),
        }

        const portionRes = await api.analyzeFoodPortion(selectedFile, portionOpts, (pct) =>
          setUploadProgress(pct)
        )
        setUploadProgress(100)

        setAnalysisResult((prev) => ({
          ...portionRes,
          model_name: prev?.model_name || scannerStatus?.model_name,
          model_version: prev?.model_version || scannerStatus?.model_version,
          confidence_warning:
            prev && confirmedLabel === prev.predicted_food ? prev.confidence_warning : null,
          top_5_predictions: prev?.top_5_predictions || [],
          alternatives: prev?.alternatives || portionRes.alternatives || [],
        }))
        setSelectedPredictionName(confirmedLabel)
        setIsFoodConfirmed(Boolean(overrideFood?.food_id || portionRes.matched_food))
        setPortionPresets(portionRes.portion_presets || [])

        const resolvedFood = overrideFood || portionRes.matched_food
        if (resolvedFood) {
          setActiveFood(resolvedFood)
          if (portionRes.portion?.estimated_grams) {
            setGramsInput(String(portionRes.portion.estimated_grams))
            setQuantitySource(portionRes.portion.quantity_source || 'ai_estimated')
            setCalculatedNutrition(portionRes.estimated_nutrition)
          } else {
            const fallbackG = resolvedFood.default_serving_size || 100
            setGramsInput(String(fallbackG))
            setQuantitySource('user_confirmed')
            await handleRecalculatePortion(fallbackG, 'user_confirmed', resolvedFood.food_id)
          }
          setShowManualSearch(false)
        } else {
          setActiveFood(null)
          setCalculatedNutrition(null)
          setShowManualSearch(true)
          setManualQuery(confirmedLabel)
        }

        toast.success(`Switched dish to ${confirmedLabel}. Review portion and nutrition below.`)
        return
      }

      // Standard AI scan: first run MobileNetV2 classification (/api/scanner/predict) for Top-5 & warnings,
      // then pass confirmed_food_name to /api/scanner/analyze-portion so OpenCV estimates portion without double inference.
      const predictRes = await api.predictFoodImage(selectedFile, (pct) =>
        setUploadProgress(Math.round(pct * 0.6))
      )
      setUploadProgress(70)

      let portionRes = null
      try {
        portionRes = await api.analyzeFoodPortion(
          selectedFile,
          {
            ...calibrationOptions,
            confirmed_food_name: predictRes.predicted_food,
            ...(predictRes.matched_food?.food_id
              ? { confirmed_food_id: predictRes.matched_food.food_id }
              : {}),
          },
          (pct) => setUploadProgress(70 + Math.round(pct * 0.3))
        )
      } catch (portionErr) {
        setPortionNotice(
          mapScannerError(portionErr) ||
            'Portion estimation is temporarily unavailable. Using standard database serving size instead.'
        )
      }
      setUploadProgress(100)

      const mergedResult = {
        success: true,
        model_name: predictRes.model_name,
        model_version: predictRes.model_version,
        predicted_food: predictRes.predicted_food,
        recognition_confidence: predictRes.confidence,
        recognition_source: 'mobilenetv2_model',
        low_recognition_confidence: predictRes.low_confidence,
        confidence_warning: predictRes.confidence_warning,
        top_5_predictions: predictRes.top_5_predictions || [],
        alternatives: predictRes.alternatives || [],
        database_match: portionRes ? portionRes.database_match : predictRes.database_match,
        matched_food: portionRes?.matched_food || predictRes.matched_food || null,
        suggested_foods:
          portionRes?.suggested_foods?.length > 0
            ? portionRes.suggested_foods
            : predictRes.suggested_foods || [],
        portion: portionRes?.portion || null,
        portion_presets: portionRes?.portion_presets || [],
        estimated_nutrition: portionRes?.estimated_nutrition || null,
        manual_confirmation_required: portionRes?.manual_confirmation_required ?? true,
        latency_ms: predictRes.latency_ms,
        message: predictRes.message,
      }

      setAnalysisResult(mergedResult)
      setSelectedPredictionName(predictRes.predicted_food)
      setIsFoodConfirmed(false)
      setPortionPresets(mergedResult.portion_presets)

      if (mergedResult.matched_food) {
        setActiveFood(mergedResult.matched_food)
        if (mergedResult.portion?.estimated_grams && mergedResult.estimated_nutrition) {
          setGramsInput(String(mergedResult.portion.estimated_grams))
          setQuantitySource(mergedResult.portion.quantity_source || 'ai_estimated')
          setCalculatedNutrition(mergedResult.estimated_nutrition)
        } else {
          applyManualFoodSelection(
            mergedResult.matched_food,
            mergedResult.portion?.estimated_grams || mergedResult.matched_food.default_serving_size || 100,
            mergedResult.portion?.estimated_grams ? 'ai_estimated' : 'user_confirmed'
          )
          setIsFoodConfirmed(false)
        }
        setShowManualSearch(false)
      } else {
        setActiveFood(null)
        setCalculatedNutrition(null)
        setShowManualSearch(true)
        setManualQuery(predictRes.predicted_food || '')
      }

      if (predictRes.low_confidence) {
        toast.warning(
          `Low confidence (${Math.round(predictRes.confidence * 100)}%) for "${predictRes.predicted_food}". Check the Top-5 predictions or search manually.`
        )
      } else if (portionRes && !portionRes.portion?.supported_food_type) {
        toast.info(
          `Identified ${predictRes.predicted_food}. Automatic portion estimation is unavailable for this dish; select grams manually.`
        )
      } else if (portionRes?.portion?.estimated_grams) {
        toast.success(
          `Identified ${predictRes.predicted_food} (~${portionRes.portion.estimated_grams} g estimated)`
        )
      } else {
        toast.success(`Identified ${predictRes.predicted_food}`)
      }
    } catch (err) {
      const msg = mapScannerError(err)
      setScanError(msg)
      if ((err?.status ?? err?.response?.status) === 503) {
        setShowManualSearch(true)
      }
      toast.error(msg)
    } finally {
      setIsAnalyzing(false)
    }
  }

  const handleSelectTopPrediction = async (foodName) => {
    if (!foodName || isAnalyzing) return
    setSelectedPredictionName(foodName)
    await runPortionAnalysis(null, foodName)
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

  const currentDiaryKey =
    activeFood && calculatedNutrition
      ? `${activeFood.food_id}:${Number(calculatedNutrition.quantity_grams || gramsInput || 100)}:${selectedMeal}`
      : ''

  const handleAddToDiary = async () => {
    if (!activeFood || !calculatedNutrition || isAddingToDiary) return
    if (addedDiaryKey && addedDiaryKey === currentDiaryKey) {
      toast.info('This meal entry was already added to your diary. Adjust grams or meal to log again.')
      return
    }
    const qtyGrams = Number(calculatedNutrition.quantity_grams || gramsInput || 100)
    const baseGrams = activeFood.default_serving_size || 100
    const multiplier = Math.round((qtyGrams / baseGrams) * 100) / 100

    setIsAddingToDiary(true)
    try {
      await addFoodToMeal(selectedMeal, {
        food_id: activeFood.food_id,
        name: activeFood.food_name,
        calories: calculatedNutrition.calories,
        protein: calculatedNutrition.protein,
        carbs: calculatedNutrition.carbohydrates,
        fat: calculatedNutrition.fat,
        fiber: calculatedNutrition.fiber,
        quantity_grams: qtyGrams,
        serving: `${qtyGrams} g`,
        quantityMultiplier: multiplier > 0 ? multiplier : 1,
        source: 'ai_food_scanner',
      })
      setAddedDiaryKey(currentDiaryKey)
      setIsFoodConfirmed(true)
      toast.success(`Added ${activeFood.food_name} (${qtyGrams} g) to ${selectedMeal}`)
    } catch (err) {
      toast.error(err?.message || 'Unable to save entry to Food Diary.')
    } finally {
      setIsAddingToDiary(false)
    }
  }

  const modelLoaded = Boolean(scannerStatus?.ai_available ?? scannerStatus?.model_loaded)
  const portionInfo = analysisResult?.portion
  const top5List =
    analysisResult?.top_5_predictions?.length > 0
      ? analysisResult.top_5_predictions
      : analysisResult
      ? [
          ...(analysisResult.predicted_food && analysisResult.recognition_confidence != null
            ? [
                {
                  food_name: analysisResult.predicted_food,
                  confidence: analysisResult.recognition_confidence,
                },
              ]
            : []),
          ...(analysisResult.alternatives || []),
        ]
      : []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            AI Food Scanner & Portion Estimator
          </h1>
          <p className="text-sm text-slate-500">
            Identify food items, segment the plate region with OpenCV, estimate portion grams, and calculate macros from PostgreSQL.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {statusLoading ? (
            <Badge variant="outline" className="gap-1.5 px-3 py-1">
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
              Checking Scanner...
            </Badge>
          ) : (
            <>
              <Badge
                variant="outline"
                className={
                  modelLoaded
                    ? 'gap-1.5 border-emerald-200 bg-emerald-50 text-emerald-700 px-3 py-1'
                    : 'gap-1.5 border-amber-200 bg-amber-50 text-amber-800 px-3 py-1'
                }
              >
                {modelLoaded ? (
                  <CheckCircle2 className="h-3.5 w-3.5" />
                ) : (
                  <AlertTriangle className="h-3.5 w-3.5" />
                )}
                {modelLoaded
                  ? `${scannerStatus.architecture} v${scannerStatus.model_version || '1.0.0'} (${scannerStatus.supported_class_count} classes)`
                  : statusError
                  ? 'Scanner Service Unreachable'
                  : 'AI Model Unavailable'}
              </Badge>
              {modelLoaded && scannerStatus?.integrity_status === 'verified' ? (
                <Badge
                  variant="outline"
                  className="gap-1.5 border-emerald-200 bg-white text-emerald-700 px-3 py-1"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Integrity Verified
                </Badge>
              ) : null}
              {portionStatus?.available ? (
                <Badge className="gap-1.5 border-emerald-200 bg-emerald-50 text-emerald-700 px-3 py-1">
                  <Scale className="h-3.5 w-3.5" />
                  OpenCV Portion Engine Active
                </Badge>
              ) : null}
            </>
          )}
        </div>
      </div>

      {/* Capabilities & Limitations Banner */}
      <Card className={modelLoaded ? 'border-slate-200 bg-slate-50/70' : 'border-amber-200 bg-amber-50/50'}>
        <CardContent className="flex flex-col gap-3 p-4">
          <div className="flex items-start gap-3">
            <Cpu className={`mt-0.5 h-5 w-5 shrink-0 ${modelLoaded ? 'text-emerald-600' : 'text-amber-600'}`} />
            <div className="flex-1 text-sm">
              <p className="font-semibold text-slate-900">
                {modelLoaded
                  ? `${scannerStatus.model_name || 'MobileNetV2 Food Classifier'} v${scannerStatus.model_version || '1.0.0'} + OpenCV Portion Estimation`
                  : 'AI Food Scanner & OpenCV Portion Estimation'}
              </p>
              <p className="mt-0.5 text-slate-600">
                {scannerStatus?.status_message ||
                  statusError ||
                  portionStatus?.limitations_note ||
                  'A single 2D photo provides approximate area-based weight estimates rather than exact physical weight. Always confirm or adjust grams manually.'}
              </p>
              {!modelLoaded && !statusLoading ? (
                <p className="mt-1.5 text-xs font-medium text-amber-800">
                  {scannerStatus?.initialization_error ||
                    statusError ||
                    'The server-side AI food classifier is currently unavailable. You can still use Manual Food Selection below to estimate portions and nutrition from PostgreSQL.'}
                </p>
              ) : modelLoaded && portionStatus?.limitations_note ? (
                <p className="mt-1 text-xs text-slate-500">{portionStatus.limitations_note}</p>
              ) : null}
            </div>
          </div>

          <div className="grid gap-3 border-t border-slate-200/80 pt-2.5 sm:grid-cols-2">
            {supportedClasses.length > 0 ? (
              <div>
                <p className="mb-1.5 text-xs font-medium text-slate-600">
                  Classifier Classes ({supportedClasses.length}):
                </p>
                <div className="flex flex-wrap gap-1">
                  {supportedClasses.map((cls) => (
                    <Badge key={cls} variant="outline" className="bg-white text-[11px] text-slate-700">
                      {cls}
                    </Badge>
                  ))}
                </div>
              </div>
            ) : null}

            {portionStatus?.supported_food_types?.length > 0 ? (
              <div>
                <p className="mb-1.5 text-xs font-medium text-slate-600">
                  Supported Portion Food Groups ({portionStatus.supported_food_types.length}):
                </p>
                <div className="flex flex-wrap gap-1">
                  {portionStatus.supported_food_types.map((grp) => (
                    <Badge
                      key={grp}
                      variant="outline"
                      className="border-emerald-200 bg-emerald-50/70 text-[11px] text-emerald-800"
                    >
                      {grp}
                    </Badge>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Upload, Camera & Optional Calibration */}
        <div className="lg:col-span-6 space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <ScanLine className="h-4 w-4 text-emerald-600" />
                Upload or Capture Food Image
              </CardTitle>
              <CardDescription>
                Supports JPG, JPEG, PNG, and WEBP (max 5 MB). Images are deleted right after analysis.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <ImageUploader
                imagePreview={previewUrl}
                onImageSelect={handleImageSelect}
                onRemoveImage={handleRemove}
                onAnalyze={() => runPortionAnalysis()}
                isAnalyzing={isAnalyzing}
                uploadProgress={uploadProgress}
              />

              {/* Optional Reference Calibration & Depth */}
              <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 space-y-3">
                <div className="flex items-center gap-2">
                  <Ruler className="h-4 w-4 text-emerald-600" />
                  <p className="text-xs font-semibold uppercase tracking-wide text-slate-700">
                    Optional Calibration &amp; Depth Inputs
                  </p>
                </div>
                <div className="grid gap-3 sm:grid-cols-3">
                  <div>
                    <Label htmlFor="ref-object" className="text-xs">
                      Reference Object
                    </Label>
                    <Select
                      id="ref-object"
                      className="mt-1"
                      value={referenceObject}
                      onChange={(e) => setReferenceObject(e.target.value)}
                    >
                      <option value="none">None (2D Frame)</option>
                      <option value="standard_plate">Standard Plate</option>
                      <option value="standard_spoon">Standard Spoon</option>
                      <option value="reference_card">ISO Reference Card</option>
                    </Select>
                  </div>
                  <div>
                    <Label htmlFor="ref-cm" className="text-xs">
                      Ref Size (cm, opt.)
                    </Label>
                    <Input
                      id="ref-cm"
                      type="number"
                      min="1"
                      max="100"
                      step="0.1"
                      placeholder={referenceObject === 'standard_plate' ? '25.0' : 'Auto'}
                      value={referenceKnownCm}
                      onChange={(e) => setReferenceKnownCm(e.target.value)}
                      className="mt-1"
                    />
                  </div>
                  <div>
                    <Label htmlFor="depth-cm" className="text-xs">
                      Food Depth (cm, opt.)
                    </Label>
                    <Input
                      id="depth-cm"
                      type="number"
                      min="0.2"
                      max="30"
                      step="0.1"
                      placeholder="Heuristic"
                      value={estimatedDepthCm}
                      onChange={(e) => setEstimatedDepthCm(e.target.value)}
                      className="mt-1"
                    />
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Visual Segmentation Overlay (Genuine OpenCV Output Only) */}
          {portionInfo?.overlay_image_base64 ? (
            <Card className="border-emerald-200">
              <CardHeader className="pb-2">
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="flex items-center gap-2 text-sm">
                    <Layers className="h-4 w-4 text-emerald-600" />
                    Detected Food Region (OpenCV Segmentation)
                  </CardTitle>
                  <Button
                    type="button"
                    variant="outline"
                    size="sm"
                    onClick={() => setShowOverlay((v) => !v)}
                  >
                    <Eye className="h-3.5 w-3.5" />
                    {showOverlay ? 'Show Original' : 'Show Mask Overlay'}
                  </Button>
                </div>
                <CardDescription>
                  Detected {portionInfo.region_count} region(s) covering{' '}
                  {Math.round((portionInfo.detected_area_ratio || 0) * 1000) / 10}% of the frame.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="overflow-hidden rounded-xl border border-slate-200 bg-slate-950/5">
                  <img
                    src={showOverlay ? portionInfo.overlay_image_base64 : previewUrl}
                    alt={showOverlay ? 'OpenCV detected food segmentation overlay' : 'Original uploaded food image'}
                    className="max-h-64 w-full object-contain"
                  />
                </div>
              </CardContent>
            </Card>
          ) : null}

          {scanError ? (
            <Card className="border-rose-200 bg-rose-50/60">
              <CardContent className="flex items-start gap-3 p-4 text-sm text-rose-800">
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
                <div className="space-y-1">
                  <p className="font-semibold">Scanner Notice</p>
                  <p>{scanError}</p>
                </div>
              </CardContent>
            </Card>
          ) : null}
        </div>

        {/* Right: Recognition + Portion Estimate + User Correction + Nutrition */}
        <div className="lg:col-span-6 space-y-5">
          {analysisResult ? (
            <>
              {/* 1. Food Recognition Result & Top-5 Selection */}
              <Card>
                <CardHeader className="pb-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <CardTitle className="flex items-center gap-2 text-base">
                        <Sparkles className="h-4 w-4 text-emerald-600" />
                        Food Recognition
                      </CardTitle>
                      {analysisResult.model_version ? (
                        <Badge variant="outline" className="text-[11px] text-slate-600">
                          v{analysisResult.model_version}
                        </Badge>
                      ) : null}
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      {analysisResult.recognition_confidence != null ? (
                        <Badge
                          variant={analysisResult.low_recognition_confidence ? 'outline' : 'default'}
                          className={
                            analysisResult.low_recognition_confidence
                              ? 'border-amber-300 bg-amber-50 text-amber-800'
                              : 'bg-emerald-600 text-white'
                          }
                        >
                          {Math.round(analysisResult.recognition_confidence * 100)}% AI Confidence
                        </Badge>
                      ) : (
                        <Badge variant="outline" className="border-emerald-200 bg-emerald-50 text-emerald-800">
                          User-Selected Food
                        </Badge>
                      )}
                      {isFoodConfirmed ? (
                        <Badge variant="outline" className="gap-1 border-emerald-200 bg-emerald-50 text-emerald-800">
                          <Check className="h-3 w-3" />
                          Confirmed
                        </Badge>
                      ) : null}
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3">
                  {analysisResult.confidence_warning ? (
                    <div
                      role="alert"
                      className="flex items-start gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900"
                    >
                      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                      <p className="leading-relaxed">{analysisResult.confidence_warning}</p>
                    </div>
                  ) : null}

                  <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <div>
                      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
                        {isFoodConfirmed ? 'Confirmed Food' : 'Predicted Food'}
                      </p>
                      <p className="mt-0.5 text-xl font-bold text-slate-900">
                        {analysisResult.predicted_food}
                      </p>
                      {analysisResult.latency_ms != null ? (
                        <p className="mt-0.5 text-[11px] text-slate-500">
                          Inference time: {Math.round(analysisResult.latency_ms)} ms
                        </p>
                      ) : null}
                    </div>
                    <div className="flex flex-wrap items-center gap-2">
                      {activeFood && !isFoodConfirmed ? (
                        <Button
                          type="button"
                          size="sm"
                          onClick={() => {
                            setIsFoodConfirmed(true)
                            toast.success(`Confirmed "${activeFood.food_name}". Ready to review grams and log.`)
                          }}
                        >
                          <Check className="h-3.5 w-3.5" />
                          Accept Food
                        </Button>
                      ) : null}
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => setShowManualSearch((prev) => !prev)}
                      >
                        <Search className="h-3.5 w-3.5" />
                        {showManualSearch ? 'Hide Manual Search' : 'Search Different Food'}
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={handleRemove}
                        disabled={isAnalyzing}
                        className="text-slate-600 hover:text-slate-900"
                      >
                        <RotateCcw className="h-3.5 w-3.5" />
                        Cancel &amp; Scan Another
                      </Button>
                    </div>
                  </div>

                  {portionNotice ? (
                    <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-800">
                      <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                      <p>{portionNotice}</p>
                    </div>
                  ) : null}

                  {top5List.length > 0 ? (
                    <div className="space-y-1.5">
                      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                        Top-{top5List.length} Predictions (click any option to switch)
                      </p>
                      {top5List.map((pred, idx) => {
                        const pct = Math.round(pred.confidence * 1000) / 10
                        const isSelected =
                          (selectedPredictionName || analysisResult.predicted_food)?.toLowerCase() ===
                          pred.food_name?.toLowerCase()
                        return (
                          <button
                            key={`${pred.food_name}-${idx}`}
                            type="button"
                            disabled={isAnalyzing}
                            onClick={() => handleSelectTopPrediction(pred.food_name)}
                            className={`flex w-full items-center gap-3 rounded-lg border px-3 py-2 text-left text-xs transition-colors ${
                              isSelected
                                ? 'border-emerald-400 bg-emerald-50/80 ring-1 ring-emerald-200'
                                : 'border-slate-200 bg-white hover:border-emerald-300 hover:bg-slate-50'
                            }`}
                          >
                            <span className="w-5 shrink-0 font-mono text-[11px] font-semibold text-slate-400">
                              #{idx + 1}
                            </span>
                            <span className="w-28 truncate font-medium text-slate-900">
                              {pred.food_name}
                            </span>
                            <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                              <div
                                className={`h-full rounded-full ${
                                  isSelected ? 'bg-emerald-600' : 'bg-emerald-500/75'
                                }`}
                                style={{ width: `${Math.min(100, Math.max(pct, 2))}%` }}
                              />
                            </div>
                            <span className="w-12 text-right font-semibold tabular-nums text-slate-700">
                              {pct}%
                            </span>
                          </button>
                        )
                      })}
                    </div>
                  ) : null}
                </CardContent>
              </Card>

              {/* 2. Portion Size Estimation Card */}
              {portionInfo ? (
                <Card className={portionInfo.manual_confirmation_required ? 'border-amber-200' : 'border-emerald-200'}>
                  <CardHeader className="pb-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <CardTitle className="flex items-center gap-2 text-base">
                        <Scale className="h-4 w-4 text-emerald-600" />
                        Portion Size Estimate
                      </CardTitle>
                      <div className="flex flex-wrap gap-1.5">
                        <Badge
                          variant="outline"
                          className={
                            quantitySource === 'ai_estimated'
                              ? 'border-sky-200 bg-sky-50 text-sky-800'
                              : 'border-emerald-200 bg-emerald-50 text-emerald-800'
                          }
                        >
                          {quantitySource === 'ai_estimated' ? 'AI Estimated' : 'User Confirmed'}
                        </Badge>
                        {portionInfo.portion_confidence != null ? (
                          <Badge variant="outline">
                            Calib. Quality {Math.round(portionInfo.portion_confidence * 100)}%
                          </Badge>
                        ) : (
                          <Badge variant="outline" className="border-amber-200 bg-amber-50 text-amber-800">
                            Uncertainty: {portionInfo.uncertainty_level}
                          </Badge>
                        )}
                      </div>
                    </div>
                    <CardDescription>
                      Method: <span className="font-mono text-xs">{portionInfo.estimation_method}</span>
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <div className="grid grid-cols-3 gap-2 text-center">
                      <div className="rounded-lg bg-slate-50 p-2.5">
                        <p className="text-[11px] font-medium text-slate-500">Est. Weight</p>
                        <p className="mt-0.5 text-lg font-bold text-slate-900">
                          {portionInfo.estimated_grams != null ? `${portionInfo.estimated_grams} g` : 'Manual'}
                        </p>
                        {portionInfo.min_grams != null && portionInfo.max_grams != null ? (
                          <p className="text-[10px] text-slate-500">
                            {portionInfo.min_grams}–{portionInfo.max_grams} g (±{portionInfo.uncertainty_percent}%)
                          </p>
                        ) : null}
                      </div>
                      <div className="rounded-lg bg-slate-50 p-2.5">
                        <p className="text-[11px] font-medium text-slate-500">Est. Volume</p>
                        <p className="mt-0.5 text-lg font-bold text-slate-900">
                          {portionInfo.estimated_volume_cm3 != null
                            ? `${Math.round(portionInfo.estimated_volume_cm3)} cm³`
                            : 'N/A'}
                        </p>
                        <p className="text-[10px] text-slate-500">
                          {portionInfo.detected_area_cm2 != null ? `${portionInfo.detected_area_cm2} cm² area` : 'No area'}
                        </p>
                      </div>
                      <div className="rounded-lg bg-slate-50 p-2.5">
                        <p className="text-[11px] font-medium text-slate-500">Food Density</p>
                        <p className="mt-0.5 text-lg font-bold text-slate-900">
                          {portionInfo.density_g_per_cm3 != null ? `${portionInfo.density_g_per_cm3}` : 'N/A'}
                        </p>
                        <p className="text-[10px] text-slate-500">g/cm³ approx.</p>
                      </div>
                    </div>

                    {portionInfo.notes?.length > 0 ? (
                      <div className="rounded-lg border border-slate-200 bg-slate-50/60 p-3 text-xs text-slate-600 space-y-1">
                        {portionInfo.notes.map((n, i) => (
                          <p key={i} className="flex items-start gap-1.5">
                            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                            <span>{n}</span>
                          </p>
                        ))}
                      </div>
                    ) : null}
                  </CardContent>
                </Card>
              ) : null}
            </>
          ) : (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Recognition, Portion &amp; Nutrition Results</CardTitle>
                <CardDescription>
                  Upload or capture a food photo to segment the dish, estimate grams, and calculate calories and macros.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex h-44 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-slate-50/70 px-6 text-center text-sm text-slate-500">
                  <Scale className="mb-2 h-6 w-6 text-slate-400" />
                  <p className="font-medium text-slate-700">No meal scanned yet</p>
                  <p className="mt-1 text-xs text-slate-500">
                    OpenCV region detection, estimated gram weight, uncertainty bounds, and PostgreSQL macros will appear here.
                  </p>
                </div>
              </CardContent>
            </Card>
          )}

          {/* 3. Suggested DB matches or no-match notice when exact food isn't matched */}
          {analysisResult && !analysisResult.database_match && !activeFood ? (
            <Card className="border-amber-200 bg-amber-50/40">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm">
                  {analysisResult.suggested_foods?.length > 0
                    ? 'Suggested Matches in Food Database'
                    : `No Exact Database Match for "${analysisResult.predicted_food}"`}
                </CardTitle>
                <CardDescription>
                  {analysisResult.suggested_foods?.length > 0
                    ? 'Select the exact dish preparation to scale nutrition accurately.'
                    : 'Use Manual Food Selection below to search the nutrition database or choose an alternative from Top-5 Predictions.'}
                </CardDescription>
              </CardHeader>
              {analysisResult.suggested_foods?.length > 0 ? (
                <CardContent className="flex flex-wrap gap-2">
                  {analysisResult.suggested_foods.map((item) => (
                    <Button
                      key={item.food_id}
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => applyManualFoodSelection(item, portionInfo?.estimated_grams || null)}
                    >
                      {item.food_name} ({item.calories} kcal / {item.default_serving_unit})
                    </Button>
                  ))}
                </CardContent>
              ) : null}
            </Card>
          ) : null}

          {/* 4. Quantity Adjustment & Nutrition Calculation Card */}
          {activeFood ? (
            <Card className="border-emerald-200">
              <CardHeader className="pb-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Database className="h-4 w-4 text-emerald-600" />
                    Nutrition: {activeFood.food_name}
                  </CardTitle>
                  <Badge variant="outline">
                    {calculatedNutrition?.quantity_grams || gramsInput || 100} g (
                    {quantitySource === 'ai_estimated' ? 'AI Estimate' : 'User Confirmed'})
                  </Badge>
                </div>
                <CardDescription>
                  Calculated from PostgreSQL per-100g composition ({activeFood.category}).
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {calculatedNutrition ? (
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
                ) : null}

                {/* Small / Medium / Large Presets */}
                {portionPresets.length > 0 ? (
                  <div>
                    <p className="mb-1.5 text-xs font-medium text-slate-600">
                      Quick Portion Presets (updates nutrition automatically):
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {portionPresets.map((preset) => (
                        <Button
                          key={preset.label}
                          type="button"
                          variant="outline"
                          size="sm"
                          disabled={isCalculating}
                          onClick={() => handleRecalculatePortion(preset.grams, 'preset')}
                        >
                          {preset.label} ({preset.grams} g)
                        </Button>
                      ))}
                    </div>
                  </div>
                ) : null}

                {/* Custom Grams Correction & Meal Logging */}
                <div className="grid gap-3 sm:grid-cols-3">
                  <div>
                    <Label htmlFor="scan-grams" className="text-xs">
                      Custom Portion (g)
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
                        onClick={() => handleRecalculatePortion(gramsInput, 'user_confirmed')}
                      >
                        {isCalculating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : 'Update'}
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
                    <Button
                      type="button"
                      className="w-full"
                      disabled={
                        !calculatedNutrition ||
                        isAddingToDiary ||
                        Boolean(addedDiaryKey && addedDiaryKey === currentDiaryKey)
                      }
                      onClick={handleAddToDiary}
                    >
                      {isAddingToDiary ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : addedDiaryKey && addedDiaryKey === currentDiaryKey ? (
                        <CheckCircle2 className="h-4 w-4" />
                      ) : (
                        <Plus className="h-4 w-4" />
                      )}
                      {isAddingToDiary
                        ? 'Adding...'
                        : addedDiaryKey && addedDiaryKey === currentDiaryKey
                        ? `Added to ${selectedMeal}`
                        : 'Add to Food Diary'}
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ) : null}

          {/* Manual Food Database Lookup / Override */}
          <Card>
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between gap-2">
                <CardTitle className="flex items-center gap-2 text-sm">
                  <Search className="h-4 w-4 text-emerald-600" />
                  Manual Food Selection &amp; Portion Analysis
                </CardTitle>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={() => setShowManualSearch((v) => !v)}
                >
                  {showManualSearch ? 'Collapse' : 'Expand'}
                </Button>
              </div>
              <CardDescription>
                Search the 139+ food database to override AI recognition or run OpenCV portion estimation for a specific dish.
              </CardDescription>
            </CardHeader>
            {showManualSearch ? (
              <CardContent className="space-y-3">
                <div className="flex gap-2">
                  <Input
                    value={manualQuery}
                    onChange={(e) => setManualQuery(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') handleManualSearch(manualQuery)
                    }}
                    placeholder="Search food (e.g. Idli, White Rice, Dosa, Grilled Chicken)..."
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
                  <div className="max-h-56 space-y-1.5 overflow-y-auto pr-1">
                    {manualResults.map((item) => (
                      <div
                        key={item.food_id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm"
                      >
                        <div>
                          <p className="font-medium text-slate-900">{item.food_name}</p>
                          <p className="text-xs text-slate-500">
                            {item.category} · {item.default_serving_unit} ({Math.round(item.calories)} kcal)
                          </p>
                        </div>
                        <div className="flex gap-1.5">
                          {selectedFile ? (
                            <Button
                              type="button"
                              size="sm"
                              disabled={isAnalyzing}
                              onClick={() => runPortionAnalysis(item)}
                            >
                              Estimate Portion
                            </Button>
                          ) : null}
                          <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => {
                              applyManualFoodSelection(item)
                              setShowManualSearch(false)
                              toast.success(`Selected ${item.food_name}. Adjust grams below.`)
                            }}
                          >
                            Select
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : manualQuery && !manualSearching ? (
                  <p className="text-xs text-slate-500">
                    Click Search to query matching entries from PostgreSQL.
                  </p>
                ) : null}
              </CardContent>
            ) : null}
          </Card>
        </div>
      </div>
    </div>
  )
}
