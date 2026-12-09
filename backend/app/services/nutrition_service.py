"""
Modular Nutrition & Macronutrient Calculation Engine (Phase 6).
Obtains daily calorie targets dynamically from the Phase 5 Calorie Calculator engine.
All recommendations are explicitly labeled as general nutrition estimates, not medical advice.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.calorie_record import CaloriePreference
from app.models.profile import UserProfile
from app.services.calorie_service import (
    CalorieCalculationError,
    FullCaloriePlanInput,
    build_calorie_plan,
)

MACRO_DISTRIBUTION_PLANS: dict[str, dict[str, float]] = {
    "Balanced Diet": {
        "protein_percentage": 25.0,
        "carbohydrates_percentage": 45.0,
        "fat_percentage": 30.0,
    },
    "High Protein": {
        "protein_percentage": 35.0,
        "carbohydrates_percentage": 40.0,
        "fat_percentage": 25.0,
    },
    "Low Carb": {
        "protein_percentage": 30.0,
        "carbohydrates_percentage": 25.0,
        "fat_percentage": 45.0,
    },
}

PROTEIN_RANGES_BY_GOAL: dict[str, dict[str, float]] = {
    "Lose Weight": {"min": 1.6, "max": 2.2, "default": 1.8},
    "Maintain Weight": {"min": 1.2, "max": 1.8, "default": 1.5},
    "Gain Weight": {"min": 1.6, "max": 2.2, "default": 2.0},
}


class NutritionCalculationError(ValueError):
    """Domain validation error for nutrition and macro calculations."""


class ProfileIncompleteError(Exception):
    """Raised when a user attempts nutrition calculation without a completed profile."""


def resolve_phase5_calorie_target(db: Session, user_id: int) -> dict:
    """Fetch the authenticated user's profile and compute their Phase 5 daily calorie target."""
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    if not profile or not profile.is_completed:
        raise ProfileIncompleteError(
            "Profile completion is required before calculating daily nutrition targets."
        )

    pref = db.scalar(select(CaloriePreference).where(CaloriePreference.user_id == user_id))
    try:
        plan = build_calorie_plan(
            FullCaloriePlanInput(
                age=profile.age,
                gender=profile.gender,
                height_cm=profile.height,
                weight_kg=profile.current_weight,
                target_weight_kg=profile.target_weight,
                activity_level=profile.activity_level,
                fitness_goal=profile.fitness_goal,
                deficit_mode=pref.deficit_mode if pref else "kcal",
                deficit_value=pref.deficit_value if pref else 500.0,
                surplus_kcal=pref.surplus_kcal if pref else 300.0,
                weekly_rate_kg=pref.weekly_rate_kg if pref else 0.5,
                custom_bmr=pref.custom_bmr if pref else None,
            )
        )
    except CalorieCalculationError as exc:
        raise NutritionCalculationError(str(exc)) from exc

    selected = plan["personalized_summary"]["selected_calorie_target"]
    maintenance = plan["maintenance"]["maintenance_calories"]
    effective_calories = selected if selected is not None else maintenance

    return {
        "daily_calories": int(effective_calories),
        "maintenance_calories": int(maintenance),
        "fitness_goal": profile.fitness_goal,
        "weight_kg": float(profile.current_weight),
        "activity_level": profile.activity_level,
        "safety_floor_fallback_used": selected is None,
    }


def calculate_protein(
    weight_kg: float,
    fitness_goal: str,
    protein_g_per_kg: float | None = None,
    daily_calories: float | None = None,
    protein_percentage: float | None = None,
    custom_protein_grams: float | None = None,
) -> dict:
    """
    Calculate daily protein target (grams) from body weight & goal range or macro percentage.
    """
    if weight_kg < 25 or weight_kg > 350:
        raise NutritionCalculationError("Weight must be between 25 kg and 350 kg.")
    if fitness_goal not in PROTEIN_RANGES_BY_GOAL:
        raise NutritionCalculationError(
            f"Unsupported fitness goal '{fitness_goal}' for protein range calculation."
        )

    rec_range = PROTEIN_RANGES_BY_GOAL[fitness_goal]

    if custom_protein_grams is not None:
        if custom_protein_grams <= 0:
            raise NutritionCalculationError("Protein target must be greater than 0 grams.")
        grams = round(custom_protein_grams, 1)
        g_per_kg = round(grams / weight_kg, 2)
        if g_per_kg < rec_range["min"] or g_per_kg > rec_range["max"]:
            raise NutritionCalculationError(
                f"Protein target ({grams}g = {g_per_kg} g/kg) is outside the recommended "
                f"{rec_range['min']}–{rec_range['max']} g/kg range for '{fitness_goal}'."
            )
        source = "custom_grams"
    elif protein_g_per_kg is not None:
        if protein_g_per_kg < rec_range["min"] or protein_g_per_kg > rec_range["max"]:
            raise NutritionCalculationError(
                f"Protein per kg ({protein_g_per_kg} g/kg) must be within the recommended "
                f"{rec_range['min']}–{rec_range['max']} g/kg range for '{fitness_goal}'."
            )
        grams = round(weight_kg * protein_g_per_kg, 1)
        g_per_kg = round(protein_g_per_kg, 2)
        source = "body_weight_range"
    elif daily_calories is not None and protein_percentage is not None:
        if protein_percentage < 0 or protein_percentage > 100:
            raise NutritionCalculationError("Protein percentage must be between 0% and 100%.")
        grams = round((daily_calories * (protein_percentage / 100.0)) / 4.0)
        g_per_kg = round(grams / weight_kg, 2)
        source = "macro_percentage"
    else:
        default_factor = rec_range["default"]
        grams = round(weight_kg * default_factor)
        g_per_kg = default_factor
        source = "body_weight_default"

    return {
        "protein_grams": float(round(grams)),
        "protein_calories": int(round(grams) * 4),
        "g_per_kg": g_per_kg,
        "recommended_range": rec_range,
        "source": source,
        "is_estimate": True,
        "note": (
            f"Estimated protein target within {rec_range['min']}–{rec_range['max']} g/kg "
            f"guidance for '{fitness_goal}'."
        ),
    }


def calculate_fat(daily_calories: float, fat_percentage: float) -> dict:
    """Calculate daily fat target in grams: Fat (g) = (Daily Calories * Fat %) / 9."""
    if daily_calories <= 0:
        raise NutritionCalculationError("Daily calories must be greater than 0.")
    if fat_percentage < 0 or fat_percentage > 100:
        raise NutritionCalculationError("Fat percentage must be between 0% and 100%.")

    fat_grams = float(round((daily_calories * (fat_percentage / 100.0)) / 9.0))
    return {
        "fat_grams": fat_grams,
        "fat_calories": int(fat_grams * 9),
        "fat_percentage": round(fat_percentage, 1),
        "is_estimate": True,
    }


def calculate_carbohydrates(
    daily_calories: float,
    protein_grams: float,
    fat_grams: float,
) -> dict:
    """
    Calculate carbohydrates using remaining calories after protein and fat:
    Carbohydrates (g) = Remaining Calories / 4
    """
    if daily_calories <= 0:
        raise NutritionCalculationError("Daily calories must be greater than 0.")
    if protein_grams < 0 or fat_grams < 0:
        raise NutritionCalculationError("Protein and fat grams cannot be negative.")

    used_calories = (protein_grams * 4.0) + (fat_grams * 9.0)
    remaining_calories = daily_calories - used_calories
    if remaining_calories < -5:
        raise NutritionCalculationError(
            "Protein and fat targets exceed the daily calorie target. Reduce protein or fat share."
        )

    safe_remaining = max(0.0, remaining_calories)
    carbs_grams = float(round(safe_remaining / 4.0))
    return {
        "carbohydrates_grams": carbs_grams,
        "carbohydrates_calories": int(carbs_grams * 4),
        "remaining_calories": int(round(safe_remaining)),
        "is_estimate": True,
    }


def calculate_fiber(daily_calories: float, custom_fiber_grams: float | None = None) -> dict:
    """Recommend daily fiber (~14g per 1,000 kcal general guidance) or validated custom target."""
    if daily_calories <= 0:
        raise NutritionCalculationError("Daily calories must be greater than 0.")

    if custom_fiber_grams is not None:
        if custom_fiber_grams < 10 or custom_fiber_grams > 70:
            raise NutritionCalculationError("Fiber target must be between 10g and 70g per day.")
        fiber = float(round(custom_fiber_grams))
    else:
        # Standard general nutrition guidance: ~14g per 1,000 kcal, clamped between 20g and 45g
        recommended = (daily_calories / 1000.0) * 14.0
        fiber = float(round(min(45.0, max(20.0, recommended))))

    return {
        "fiber_grams": fiber,
        "is_estimate": True,
        "note": "General nutrition guidance (~14 g per 1,000 kcal). Adjust for digestive comfort.",
    }


def calculate_water(weight_kg: float, custom_water_liters: float | None = None) -> dict:
    """Estimate daily water requirement from body weight (~35 ml/kg) or custom target."""
    if weight_kg < 25 or weight_kg > 350:
        raise NutritionCalculationError("Weight must be between 25 kg and 350 kg.")

    if custom_water_liters is not None:
        if custom_water_liters < 1.0 or custom_water_liters > 8.0:
            raise NutritionCalculationError("Water goal must be between 1.0 L and 8.0 L per day.")
        liters = round(custom_water_liters, 2)
    else:
        liters = round(min(5.5, max(1.8, weight_kg * 0.035)), 1)

    milliliters = int(round(liters * 1000))
    return {
        "water_liters": liters,
        "water_ml": milliliters,
        "is_estimate": True,
        "note": (
            "Estimated from body weight (~35 ml/kg). Actual hydration requirements vary depending "
            "on climate, sweat rate, exercise intensity, and individual needs."
        ),
    }


def calculate_macro_percentages(
    protein_grams: float,
    carbohydrates_grams: float,
    fat_grams: float,
) -> dict:
    """Compute actual calorie share percentages across protein, carbohydrates, and fat."""
    p_cal = max(0.0, protein_grams * 4.0)
    c_cal = max(0.0, carbohydrates_grams * 4.0)
    f_cal = max(0.0, fat_grams * 9.0)
    total_cal = p_cal + c_cal + f_cal

    if total_cal <= 0:
        return {
            "protein_percentage": 0.0,
            "carbohydrates_percentage": 0.0,
            "fat_percentage": 0.0,
            "total_macro_calories": 0,
        }

    p_pct = round((p_cal / total_cal) * 100.0, 1)
    f_pct = round((f_cal / total_cal) * 100.0, 1)
    c_pct = round(100.0 - p_pct - f_pct, 1)
    return {
        "protein_percentage": p_pct,
        "carbohydrates_percentage": c_pct,
        "fat_percentage": f_pct,
        "total_macro_calories": int(round(total_cal)),
    }


def calculate_daily_macros(
    daily_calories: int,
    weight_kg: float,
    fitness_goal: str,
    plan_type: str = "Balanced Diet",
    protein_percentage: float | None = None,
    carbohydrates_percentage: float | None = None,
    fat_percentage: float | None = None,
    protein_g_per_kg: float | None = None,
    custom_protein_grams: float | None = None,
    custom_fiber_grams: float | None = None,
    custom_water_liters: float | None = None,
) -> dict:
    """
    Compute complete daily nutrition targets (protein, carbs, fat, fiber, water)
    derived consistently from the Phase 5 daily calorie target.
    """
    if daily_calories <= 0:
        raise NutritionCalculationError("Daily calorie target must be greater than 0.")

    if plan_type in MACRO_DISTRIBUTION_PLANS:
        preset = MACRO_DISTRIBUTION_PLANS[plan_type]
        p_pct = preset["protein_percentage"]
        c_pct = preset["carbohydrates_percentage"]
        f_pct = preset["fat_percentage"]
    elif plan_type == "Custom Distribution":
        if (
            protein_percentage is None
            or carbohydrates_percentage is None
            or fat_percentage is None
        ):
            raise NutritionCalculationError(
                "Custom Distribution requires protein, carbohydrate, and fat percentages."
            )
        if protein_percentage < 0 or carbohydrates_percentage < 0 or fat_percentage < 0:
            raise NutritionCalculationError("Macro percentages cannot be negative.")
        total_pct = round(protein_percentage + carbohydrates_percentage + fat_percentage, 2)
        if abs(total_pct - 100.0) > 0.01:
            raise NutritionCalculationError(
                f"Macro percentages must sum to 100% (currently {total_pct}%)."
            )
        p_pct = round(protein_percentage, 1)
        c_pct = round(carbohydrates_percentage, 1)
        f_pct = round(fat_percentage, 1)
    else:
        raise NutritionCalculationError(
            f"Unsupported macro plan '{plan_type}'. Choose Balanced Diet, High Protein, Low Carb, or Custom Distribution."
        )

    fat_res = calculate_fat(daily_calories, f_pct)
    protein_res = calculate_protein(
        weight_kg=weight_kg,
        fitness_goal=fitness_goal,
        protein_g_per_kg=protein_g_per_kg,
        daily_calories=daily_calories,
        protein_percentage=p_pct,
        custom_protein_grams=custom_protein_grams,
    )
    carbs_res = calculate_carbohydrates(
        daily_calories=daily_calories,
        protein_grams=protein_res["protein_grams"],
        fat_grams=fat_res["fat_grams"],
    )
    fiber_res = calculate_fiber(daily_calories, custom_fiber_grams=custom_fiber_grams)
    water_res = calculate_water(weight_kg, custom_water_liters=custom_water_liters)

    actual_pcts = calculate_macro_percentages(
        protein_grams=protein_res["protein_grams"],
        carbohydrates_grams=carbs_res["carbohydrates_grams"],
        fat_grams=fat_res["fat_grams"],
    )

    return {
        "plan_type": plan_type,
        "fitness_goal": fitness_goal,
        "daily_calories": int(daily_calories),
        "protein_grams": protein_res["protein_grams"],
        "carbohydrates_grams": carbs_res["carbohydrates_grams"],
        "fat_grams": fat_res["fat_grams"],
        "fiber_grams": fiber_res["fiber_grams"],
        "water_liters": water_res["water_liters"],
        "water_ml": water_res["water_ml"],
        "protein_percentage": actual_pcts["protein_percentage"]
        if (protein_g_per_kg is not None or custom_protein_grams is not None)
        else p_pct,
        "carbohydrates_percentage": actual_pcts["carbohydrates_percentage"]
        if (protein_g_per_kg is not None or custom_protein_grams is not None)
        else c_pct,
        "fat_percentage": actual_pcts["fat_percentage"]
        if (protein_g_per_kg is not None or custom_protein_grams is not None)
        else f_pct,
        "protein_g_per_kg": protein_res["g_per_kg"],
        "protein_recommended_range": protein_res["recommended_range"],
        "total_macro_calories": actual_pcts["total_macro_calories"],
        "protein_note": protein_res["note"],
        "fiber_note": fiber_res["note"],
        "water_note": water_res["note"],
        "is_estimate": True,
        "disclaimer": (
            "All nutrition targets are general estimates derived from your Phase 5 calorie target "
            "and profile—not medical or disease-specific dietary prescriptions."
        ),
    }

