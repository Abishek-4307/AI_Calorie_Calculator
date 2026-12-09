"""
Modular Calorie Calculation Engine (Phase 5).
Implements Mifflin-St Jeor BMR, TDEE, Maintenance, moderate Deficit/Surplus,
and approximate Weight Goal duration estimates.
All outputs are explicitly labeled as physiological estimates rather than exact measurements.
"""

from dataclasses import dataclass

ACTIVITY_MULTIPLIERS: dict[str, float] = {
    "Sedentary": 1.2,
    "Lightly Active": 1.375,
    "Moderately Active": 1.55,
    "Very Active": 1.725,
    "Extremely Active": 1.9,
}

VALID_FITNESS_GOALS = {"Lose Weight", "Maintain Weight", "Gain Weight"}
VALID_GENDERS = {"Male", "Female", "Other"}

SAFETY_FLOOR_KCAL: dict[str, int] = {
    "Female": 1200,
    "Male": 1500,
    "Other": 1350,
}

MIN_DEFICIT_KCAL = 150
MAX_DEFICIT_KCAL = 750
MIN_DEFICIT_PERCENT = 5.0
MAX_DEFICIT_PERCENT = 25.0

MIN_SURPLUS_KCAL = 100
MAX_SURPLUS_KCAL = 500


class CalorieCalculationError(ValueError):
    """Domain validation error raised when inputs or safety constraints fail."""


def _validate_biometrics(age: int, gender: str, height_cm: float, weight_kg: float) -> None:
    if not isinstance(age, int) or age < 12 or age > 100:
        raise CalorieCalculationError("Age must be a whole number between 12 and 100 years.")
    if gender not in VALID_GENDERS:
        raise CalorieCalculationError("Gender must be Male, Female, or Other.")
    if height_cm < 100 or height_cm > 250:
        raise CalorieCalculationError("Height must be between 100 cm and 250 cm.")
    if weight_kg < 25 or weight_kg > 350:
        raise CalorieCalculationError("Weight must be between 25 kg and 350 kg.")


def calculate_bmr(
    age: int,
    gender: str,
    height_cm: float,
    weight_kg: float,
    custom_bmr: float | None = None,
) -> dict:
    """
    Calculate Basal Metabolic Rate (kcal/day) using the Mifflin-St Jeor equation.
    For individuals outside Male/Female equation categories, does not apply an arbitrary formula
    and instead uses a clinician-informed or manually configured BMR estimate.
    """
    _validate_biometrics(age, gender, height_cm, weight_kg)

    if gender == "Male":
        bmr_raw = (10 * weight_kg) + (6.25 * height_cm) - (5 * age) + 5
        return {
            "bmr": round(bmr_raw),
            "equation": "Mifflin-St Jeor (Male)",
            "bmr_source": "mifflin_st_jeor",
            "is_estimate": True,
            "note": "Estimated resting energy expenditure using the Mifflin-St Jeor equation.",
        }

    if gender == "Female":
        bmr_raw = (10 * weight_kg) + (6.25 * height_cm) - (5 * age) - 161
        return {
            "bmr": round(bmr_raw),
            "equation": "Mifflin-St Jeor (Female)",
            "bmr_source": "mifflin_st_jeor",
            "is_estimate": True,
            "note": "Estimated resting energy expenditure using the Mifflin-St Jeor equation.",
        }

    # Gender == "Other": avoid assigning an arbitrary sex-specific constant
    if custom_bmr is None:
        raise CalorieCalculationError(
            "The standard Mifflin-St Jeor equation only defines constants for male and female "
            "categories. Please provide a clinician-informed or manually configured BMR estimate "
            "(between 800 and 5000 kcal/day) rather than using an arbitrary formula."
        )

    if custom_bmr < 800 or custom_bmr > 5000:
        raise CalorieCalculationError(
            "Manually configured or clinician-informed BMR must be between 800 and 5000 kcal/day."
        )

    return {
        "bmr": round(custom_bmr),
        "equation": "Clinician-Informed / Manual BMR Estimate",
        "bmr_source": "manual_or_clinician",
        "is_estimate": True,
        "note": (
            "Standard Mifflin-St Jeor constants are validated for binary male/female categories; "
            "using your clinician-informed or manually configured BMR estimate."
        ),
    }


def calculate_tdee(bmr: float, activity_level: str) -> dict:
    """Estimate Total Daily Energy Expenditure as BMR * Activity Factor."""
    if bmr <= 0:
        raise CalorieCalculationError("BMR must be greater than 0 kcal/day.")
    if activity_level not in ACTIVITY_MULTIPLIERS:
        raise CalorieCalculationError(
            f"Unsupported activity level '{activity_level}'. Choose from: {', '.join(ACTIVITY_MULTIPLIERS)}."
        )

    factor = ACTIVITY_MULTIPLIERS[activity_level]
    tdee = round(bmr * factor)
    return {
        "bmr": round(bmr),
        "activity_level": activity_level,
        "activity_factor": factor,
        "tdee": tdee,
        "is_estimate": True,
        "note": (
            f"Estimated TDEE ({tdee} kcal/day) = BMR ({round(bmr)}) × {factor} ({activity_level}). "
            "Actual daily expenditure varies with non-exercise movement and metabolism."
        ),
    }


def calculate_maintenance_calories(tdee: float) -> dict:
    """Return daily estimated maintenance requirement equal to TDEE."""
    if tdee <= 0:
        raise CalorieCalculationError("TDEE must be greater than 0 kcal/day.")
    maintenance = round(tdee)
    return {
        "maintenance_calories": maintenance,
        "is_estimate": True,
        "note": (
            f"Estimated maintenance intake is {maintenance} kcal/day to maintain current body weight."
        ),
    }


def calculate_calorie_deficit(
    maintenance_calories: float,
    gender: str = "Male",
    deficit_mode: str = "kcal",
    deficit_value: float = 500,
) -> dict:
    """
    Calculate a moderate, safe calorie deficit target.
    Rejects aggressive deficits and flags or clamps targets that would fall below safety floors.
    """
    if maintenance_calories <= 0:
        raise CalorieCalculationError("Maintenance calories must be greater than 0.")
    if gender not in VALID_GENDERS:
        raise CalorieCalculationError("Gender must be Male, Female, or Other.")

    safety_floor = SAFETY_FLOOR_KCAL[gender]
    maintenance = round(maintenance_calories)

    if deficit_mode == "kcal":
        if deficit_value < MIN_DEFICIT_KCAL or deficit_value > MAX_DEFICIT_KCAL:
            raise CalorieCalculationError(
                f"Moderate calorie deficit must be between {MIN_DEFICIT_KCAL} and {MAX_DEFICIT_KCAL} kcal/day. "
                "Aggressive deficits are not permitted."
            )
        requested_deficit = round(deficit_value)
    elif deficit_mode == "percent":
        if deficit_value < MIN_DEFICIT_PERCENT or deficit_value > MAX_DEFICIT_PERCENT:
            raise CalorieCalculationError(
                f"Percentage-based deficit must be between {MIN_DEFICIT_PERCENT}% and {MAX_DEFICIT_PERCENT}%. "
                "Aggressive deficits are not permitted."
            )
        requested_deficit = round(maintenance * (deficit_value / 100.0))
        if requested_deficit > MAX_DEFICIT_KCAL:
            requested_deficit = MAX_DEFICIT_KCAL
    else:
        raise CalorieCalculationError("Deficit mode must be 'kcal' or 'percent'.")

    # Flag when maintenance itself is at or below the safety floor
    if maintenance <= safety_floor:
        return {
            "maintenance_calories": maintenance,
            "deficit_mode": deficit_mode,
            "requested_deficit": requested_deficit,
            "applied_deficit": 0,
            "daily_calorie_target": None,
            "safety_floor": safety_floor,
            "safe_target_established": False,
            "safety_adjusted": False,
            "is_estimate": True,
            "warning": (
                f"A safe calorie deficit target could not be established automatically because "
                f"estimated maintenance ({maintenance} kcal/day) is at or below the safety floor "
                f"({safety_floor} kcal/day). Do not follow an extremely low-calorie diet without "
                "qualified medical supervision."
            ),
            "note": "Weight-loss rates are estimates; consult a healthcare professional.",
        }

    raw_target = maintenance - requested_deficit
    safety_adjusted = False
    warning = None

    if raw_target < safety_floor:
        target = safety_floor
        applied_deficit = maintenance - safety_floor
        safety_adjusted = True
        warning = (
            f"Requested deficit ({requested_deficit} kcal/day) would place intake below the "
            f"{safety_floor} kcal/day safety threshold. Target was capped at {safety_floor} kcal/day "
            f"(an effective {applied_deficit} kcal/day deficit)."
        )
    else:
        target = raw_target
        applied_deficit = requested_deficit

    return {
        "maintenance_calories": maintenance,
        "deficit_mode": deficit_mode,
        "requested_deficit": requested_deficit,
        "applied_deficit": applied_deficit,
        "daily_calorie_target": target,
        "safety_floor": safety_floor,
        "safe_target_established": True,
        "safety_adjusted": safety_adjusted,
        "is_estimate": True,
        "warning": warning,
        "note": (
            "Estimated moderate deficit target. Individual weight-loss rates vary based on "
            "metabolic adaptation, hydration, and daily adherence."
        ),
    }


def calculate_calorie_surplus(
    maintenance_calories: float,
    surplus_kcal: float = 300,
) -> dict:
    """Calculate a conservative calorie surplus target for lean weight gain."""
    if maintenance_calories <= 0:
        raise CalorieCalculationError("Maintenance calories must be greater than 0.")
    if surplus_kcal < MIN_SURPLUS_KCAL or surplus_kcal > MAX_SURPLUS_KCAL:
        raise CalorieCalculationError(
            f"Conservative calorie surplus must be between {MIN_SURPLUS_KCAL} and {MAX_SURPLUS_KCAL} kcal/day."
        )

    maintenance = round(maintenance_calories)
    selected_surplus = round(surplus_kcal)
    target = maintenance + selected_surplus

    return {
        "maintenance_calories": maintenance,
        "selected_surplus": selected_surplus,
        "daily_calorie_target": target,
        "is_estimate": True,
        "note": (
            f"Conservative +{selected_surplus} kcal/day surplus estimate designed to support "
            "gradual lean tissue gain while limiting excess fat accumulation."
        ),
    }


def estimate_weight_change(
    current_weight: float,
    target_weight: float,
    weekly_rate_kg: float = 0.5,
) -> dict:
    """
    Estimate weight difference, direction, and approximate duration.
    Explicitly avoids presenting a rigid calorie-to-weight rule as an exact physiological guarantee.
    """
    if current_weight < 25 or current_weight > 350:
        raise CalorieCalculationError("Current weight must be between 25 kg and 350 kg.")
    if target_weight < 25 or target_weight > 350:
        raise CalorieCalculationError("Target weight must be between 25 kg and 350 kg.")
    if weekly_rate_kg < 0.1 or weekly_rate_kg > 1.0:
        raise CalorieCalculationError(
            "Desired weekly weight change must be between 0.1 kg and 1.0 kg per week."
        )

    diff = round(abs(target_weight - current_weight), 2)
    if target_weight < current_weight:
        direction = "lose"
    elif target_weight > current_weight:
        direction = "gain"
    else:
        direction = "maintain"

    if direction == "maintain" or diff == 0:
        approx_weeks = 0.0
        approx_months = 0.0
    else:
        approx_weeks = round(diff / weekly_rate_kg, 1)
        approx_months = round(approx_weeks / 4.33, 1)

    return {
        "current_weight": round(current_weight, 2),
        "target_weight": round(target_weight, 2),
        "weight_difference_kg": diff,
        "direction": direction,
        "desired_weekly_change_kg": round(weekly_rate_kg, 2),
        "approximate_weeks": approx_weeks,
        "approximate_months": approx_months,
        "is_estimate": True,
        "note": (
            "Approximate timeline only—actual weight trajectories vary nonlinearly due to "
            "metabolic adaptation, glycogen/water shifts, and body composition changes."
        ),
    }


@dataclass
class FullCaloriePlanInput:
    age: int
    gender: str
    height_cm: float
    weight_kg: float
    target_weight_kg: float
    activity_level: str
    fitness_goal: str
    deficit_mode: str = "kcal"
    deficit_value: float = 500
    surplus_kcal: float = 300
    weekly_rate_kg: float = 0.5
    custom_bmr: float | None = None


def build_calorie_plan(params: FullCaloriePlanInput) -> dict:
    """Orchestrate the full Phase 5 calorie estimation breakdown."""
    if params.fitness_goal not in VALID_FITNESS_GOALS:
        raise CalorieCalculationError(
            f"Invalid fitness goal '{params.fitness_goal}'. Must be Lose Weight, Maintain Weight, or Gain Weight."
        )

    bmr_res = calculate_bmr(
        age=params.age,
        gender=params.gender,
        height_cm=params.height_cm,
        weight_kg=params.weight_kg,
        custom_bmr=params.custom_bmr,
    )
    tdee_res = calculate_tdee(bmr_res["bmr"], params.activity_level)
    maint_res = calculate_maintenance_calories(tdee_res["tdee"])
    deficit_res = calculate_calorie_deficit(
        maint_res["maintenance_calories"],
        gender=params.gender,
        deficit_mode=params.deficit_mode,
        deficit_value=params.deficit_value,
    )
    surplus_res = calculate_calorie_surplus(
        maint_res["maintenance_calories"],
        surplus_kcal=params.surplus_kcal,
    )
    weight_goal_res = estimate_weight_change(
        current_weight=params.weight_kg,
        target_weight=params.target_weight_kg,
        weekly_rate_kg=params.weekly_rate_kg,
    )

    maintenance_kcal = maint_res["maintenance_calories"]

    if params.fitness_goal == "Lose Weight":
        selected_target = deficit_res["daily_calorie_target"]
        if selected_target is None:
            calorie_diff = 0
            explanation = (
                deficit_res["warning"]
                or "A safe deficit target could not be established at this maintenance level."
            )
        else:
            calorie_diff = selected_target - maintenance_kcal
            explanation = (
                f"To support your 'Lose Weight' goal, your estimated target is {selected_target:,} kcal/day "
                f"({abs(calorie_diff):,} kcal/day below your estimated {maintenance_kcal:,} kcal/day maintenance)."
            )
            if deficit_res["safety_adjusted"]:
                explanation += f" {deficit_res['warning']}"
    elif params.fitness_goal == "Gain Weight":
        selected_target = surplus_res["daily_calorie_target"]
        calorie_diff = selected_target - maintenance_kcal
        explanation = (
            f"To support your 'Gain Weight' goal, your estimated target is {selected_target:,} kcal/day "
            f"(+{calorie_diff:,} kcal/day above your estimated {maintenance_kcal:,} kcal/day maintenance)."
        )
    else:
        selected_target = maintenance_kcal
        calorie_diff = 0
        explanation = (
            f"To support your 'Maintain Weight' goal, your estimated target matches your "
            f"maintenance energy requirement of {maintenance_kcal:,} kcal/day."
        )

    return {
        "bmr": bmr_res,
        "tdee": tdee_res,
        "maintenance": maint_res,
        "deficit": deficit_res,
        "surplus": surplus_res,
        "weight_goal": weight_goal_res,
        "personalized_summary": {
            "estimated_maintenance_calories": maintenance_kcal,
            "selected_calorie_target": selected_target,
            "estimated_calorie_difference": calorie_diff,
            "selected_fitness_goal": params.fitness_goal,
            "explanation": explanation,
            "is_estimate": True,
        },
    }

