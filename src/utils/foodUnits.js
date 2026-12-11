/**
 * Shared unit metadata, conversion, and display formatting helpers
 * for manual food search, Food Database, AddFoodModal, and FoodDiary.
 */

export function roundToOne(value) {
  return Math.round((Number(value) || 0) * 10) / 10
}

export function roundToTwo(value) {
  return Math.round((Number(value) || 0) * 100) / 100
}

export function formatNumberCompact(value) {
  const rounded = roundToTwo(value)
  if (Math.abs(rounded - Math.round(rounded)) < 1e-6) {
    return String(Math.round(rounded))
  }
  return String(rounded)
}

export function getFoodUnitMeta(food) {
  if (!food) {
    return {
      servingUnit: 'grams',
      unitType: 'weight',
      referenceQuantity: 100,
      gramsPerUnit: 1,
      defaultServingSize: 100,
    }
  }

  const defaultServingSize = Number(food.default_serving_size ?? 100) || 100
  const labelLower = String(food.default_serving_unit || food.serving || '').toLowerCase()

  let servingUnit = food.serving_unit
  let unitType = food.unit_type
  let referenceQuantity = food.reference_quantity != null ? Number(food.reference_quantity) : null

  if (!servingUnit || !unitType) {
    if (labelLower.includes('ml')) {
      servingUnit = 'ml'
      unitType = 'volume'
    } else if (labelLower.includes('slice')) {
      servingUnit = 'slices'
      unitType = 'count'
    } else if (
      labelLower.includes('piece') ||
      labelLower.includes('egg') ||
      labelLower.includes('fillet') ||
      labelLower.includes('sandwich')
    ) {
      servingUnit = 'pieces'
      unitType = 'count'
    } else {
      servingUnit = 'grams'
      unitType = 'weight'
    }
  }

  if (!referenceQuantity || referenceQuantity <= 0) {
    referenceQuantity = unitType === 'count' ? 1 : defaultServingSize
  }

  const gramsPerUnit =
    food.grams_per_unit != null && Number(food.grams_per_unit) > 0
      ? Number(food.grams_per_unit)
      : unitType === 'weight'
        ? 1
        : Math.round((defaultServingSize / referenceQuantity) * 10000) / 10000

  return {
    servingUnit,
    unitType,
    referenceQuantity,
    gramsPerUnit,
    defaultServingSize,
  }
}

export function computeGramsFromUnit(food, unitQuantity) {
  const qty = Number(unitQuantity)
  if (!Number.isFinite(qty) || qty <= 0) return 0
  const { unitType, gramsPerUnit } = getFoodUnitMeta(food)
  if (unitType === 'weight') return roundToTwo(qty)
  return roundToTwo(qty * gramsPerUnit)
}

export function computeScaledNutrition(food, grams) {
  const g = Number(grams)
  if (!food || !Number.isFinite(g) || g <= 0) return null
  const factor = g / 100
  const cal100 = Number(food.calories_per_100g ?? food.calories ?? 0)
  const pro100 = Number(food.protein_per_100g ?? food.protein ?? 0)
  const carb100 = Number(food.carbohydrates_per_100g ?? food.carbs_per_100g ?? food.carbohydrates ?? food.carbs ?? 0)
  const fat100 = Number(food.fat_per_100g ?? food.fat ?? 0)
  const fib100 = Number(food.fiber_per_100g ?? food.fiber ?? 0)

  return {
    calories: roundToOne(cal100 * factor),
    protein: roundToOne(pro100 * factor),
    carbs: roundToOne(carb100 * factor),
    fat: roundToOne(fat100 * factor),
    fiber: roundToOne(fib100 * factor),
  }
}

export function getReferenceServingSummary(food) {
  const meta = getFoodUnitMeta(food)
  const refGrams = computeGramsFromUnit(food, meta.referenceQuantity)
  const scaled = computeScaledNutrition(food, refGrams) || {
    calories: Number(food?.calories || 0),
    protein: Number(food?.protein || 0),
    carbs: Number(food?.carbohydrates ?? food?.carbs ?? 0),
    fat: Number(food?.fat || 0),
    fiber: Number(food?.fiber || 0),
  }

  let shortLabel
  if (meta.unitType === 'count') {
    const qtyText = formatNumberCompact(meta.referenceQuantity)
    const singular = meta.servingUnit === 'slices' ? 'slice' : 'piece'
    const unitWord = meta.referenceQuantity === 1 ? singular : meta.servingUnit
    shortLabel = `${qtyText} ${unitWord}`
  } else if (meta.unitType === 'volume') {
    shortLabel = `${formatNumberCompact(meta.referenceQuantity)} ml`
  } else {
    shortLabel = `${formatNumberCompact(meta.referenceQuantity)} g`
  }

  return {
    ...meta,
    ...scaled,
    refGrams,
    shortLabel,
  }
}

export function formatUnitDisplay(unitQuantity, unitName, grams) {
  const unit = String(unitName || 'grams').trim().toLowerCase()
  const gText = formatNumberCompact(grams)

  if (unit === 'grams' || unit === 'gram' || unit === 'g') {
    return `${gText} g`
  }

  const qty = unitQuantity != null ? Number(unitQuantity) : Number(grams)
  const qText = formatNumberCompact(qty)

  if (unit === 'ml') {
    return `${qText} ml`
  }
  if (unit === 'pieces') {
    const word = Math.abs(qty - 1) < 1e-6 ? 'piece' : 'pieces'
    return `${qText} ${word} (${gText} g)`
  }
  if (unit === 'slices') {
    const word = Math.abs(qty - 1) < 1e-6 ? 'slice' : 'slices'
    return `${qText} ${word} (${gText} g)`
  }
  return `${qText} ${unit} (${gText} g)`
}

export function getUnitQuickPresets(food) {
  const meta = getFoodUnitMeta(food)
  if (meta.unitType === 'count') {
    return [1, 2, 3, 4].map((n) => ({
      label: `${n} ${n === 1 ? (meta.servingUnit === 'slices' ? 'slice' : 'piece') : meta.servingUnit}`,
      unitQuantity: n,
    }))
  }
  if (meta.unitType === 'volume') {
    if (meta.referenceQuantity <= 30) {
      return [5, 10, 15, 30].map((v) => ({ label: `${v} ml`, unitQuantity: v }))
    }
    return [100, 150, 200, 250].map((v) => ({ label: `${v} ml`, unitQuantity: v }))
  }
  return [50, 100, 150, 200, 250].map((v) => ({ label: `${v} g`, unitQuantity: v }))
}
