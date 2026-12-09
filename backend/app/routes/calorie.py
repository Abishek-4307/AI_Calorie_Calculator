"""Advanced Calorie Calculator API endpoints (Phase 5)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.calorie_record import CalorieHistory, CaloriePreference
from app.models.profile import UserProfile
from app.models.user import User
from app.schemas.calorie_schema import (
    CalorieCalculateOverridesRequest,
    CalorieCalculationFullResponse,
    CalorieHistoryItemResponse,
    CalorieHistoryListResponse,
    CaloriePreferencesReadResponse,
    CaloriePreferencesSaveResponse,
    CaloriePreferencesUpdateRequest,
    ProfileInputsSnapshot,
)
from app.services.auth_context import get_current_user
from app.services.calorie_service import (
    CalorieCalculationError,
    FullCaloriePlanInput,
    build_calorie_plan,
)

router = APIRouter(prefix="/api/calorie", tags=["Calorie Calculator"])


def _get_completed_profile_or_403(db: Session, user_id: int) -> UserProfile:
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    if not profile or not profile.is_completed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Profile completion is required before accessing the calorie calculator.",
        )
    return profile


def _get_or_default_prefs(db: Session, user_id: int) -> dict:
    pref = db.scalar(select(CaloriePreference).where(CaloriePreference.user_id == user_id))
    if not pref:
        return {
            "deficit_mode": "kcal",
            "deficit_value": 500.0,
            "surplus_kcal": 300.0,
            "weekly_rate_kg": 0.5,
            "custom_bmr": None,
        }
    return {
        "deficit_mode": pref.deficit_mode,
        "deficit_value": pref.deficit_value,
        "surplus_kcal": pref.surplus_kcal,
        "weekly_rate_kg": pref.weekly_rate_kg,
        "custom_bmr": pref.custom_bmr,
    }


def _execute_plan_or_422(params: FullCaloriePlanInput) -> dict:
    try:
        return build_calorie_plan(params)
    except CalorieCalculationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc


@router.get(
    "/summary",
    response_model=CalorieCalculationFullResponse,
    status_code=status.HTTP_200_OK,
    summary="Get personalized calorie summary from saved profile",
    description="Automatically computes BMR, TDEE, maintenance, deficit, surplus, and weight-goal estimates from the authenticated user's PostgreSQL profile and saved preferences.",
)
def get_calorie_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_completed_profile_or_403(db, current_user.user_id)
    prefs = _get_or_default_prefs(db, current_user.user_id)

    params = FullCaloriePlanInput(
        age=profile.age,
        gender=profile.gender,
        height_cm=profile.height,
        weight_kg=profile.current_weight,
        target_weight_kg=profile.target_weight,
        activity_level=profile.activity_level,
        fitness_goal=profile.fitness_goal,
        deficit_mode=prefs["deficit_mode"],
        deficit_value=prefs["deficit_value"],
        surplus_kcal=prefs["surplus_kcal"],
        weekly_rate_kg=prefs["weekly_rate_kg"],
        custom_bmr=prefs["custom_bmr"],
    )
    result = _execute_plan_or_422(params)

    return CalorieCalculationFullResponse(
        inputs=ProfileInputsSnapshot(
            age=params.age,
            gender=params.gender,
            height=params.height_cm,
            weight=params.weight_kg,
            target_weight=params.target_weight_kg,
            activity_level=params.activity_level,
            fitness_goal=params.fitness_goal,
            deficit_mode=params.deficit_mode,
            deficit_value=params.deficit_value,
            surplus_kcal=params.surplus_kcal,
            weekly_rate_kg=params.weekly_rate_kg,
            custom_bmr=params.custom_bmr,
            using_overrides=False,
        ),
        **result,
    )


@router.post(
    "/calculate",
    response_model=CalorieCalculationFullResponse,
    status_code=status.HTTP_200_OK,
    summary="Calculate calories with optional temporary overrides",
    description="Uses the authenticated user's PostgreSQL profile as defaults, applies any temporary overrides without altering the saved profile, and stores calculation history.",
)
def calculate_calories(
    payload: CalorieCalculateOverridesRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = _get_completed_profile_or_403(db, current_user.user_id)
    prefs = _get_or_default_prefs(db, current_user.user_id)
    req = payload or CalorieCalculateOverridesRequest()

    age = req.age if req.age is not None else profile.age
    gender = req.gender if req.gender is not None else profile.gender
    height_cm = req.height if req.height is not None else profile.height
    weight_kg = req.weight if req.weight is not None else profile.current_weight
    target_weight_kg = req.target_weight if req.target_weight is not None else profile.target_weight
    activity_level = req.activity_level if req.activity_level is not None else profile.activity_level
    fitness_goal = req.fitness_goal if req.fitness_goal is not None else profile.fitness_goal
    deficit_mode = req.deficit_mode if req.deficit_mode is not None else prefs["deficit_mode"]
    deficit_value = req.deficit_value if req.deficit_value is not None else prefs["deficit_value"]
    surplus_kcal = req.surplus_kcal if req.surplus_kcal is not None else prefs["surplus_kcal"]
    weekly_rate_kg = req.weekly_rate_kg if req.weekly_rate_kg is not None else prefs["weekly_rate_kg"]
    custom_bmr = req.custom_bmr if req.custom_bmr is not None else prefs["custom_bmr"]

    using_overrides = any(
        val is not None
        for val in (
            req.age,
            req.gender,
            req.height,
            req.weight,
            req.target_weight,
            req.activity_level,
            req.fitness_goal,
            req.deficit_mode,
            req.deficit_value,
            req.surplus_kcal,
            req.weekly_rate_kg,
            req.custom_bmr,
        )
    )

    params = FullCaloriePlanInput(
        age=age,
        gender=gender,
        height_cm=height_cm,
        weight_kg=weight_kg,
        target_weight_kg=target_weight_kg,
        activity_level=activity_level,
        fitness_goal=fitness_goal,
        deficit_mode=deficit_mode,
        deficit_value=deficit_value,
        surplus_kcal=surplus_kcal,
        weekly_rate_kg=weekly_rate_kg,
        custom_bmr=custom_bmr,
    )
    result = _execute_plan_or_422(params)

    if req.save_history:
        history_entry = CalorieHistory(
            user_id=current_user.user_id,
            age=age,
            gender=gender,
            height_cm=height_cm,
            weight_kg=weight_kg,
            activity_level=activity_level,
            fitness_goal=fitness_goal,
            bmr=result["bmr"]["bmr"],
            tdee=result["tdee"]["tdee"],
            maintenance_calories=result["maintenance"]["maintenance_calories"],
            deficit_target=result["deficit"]["daily_calorie_target"],
            surplus_target=result["surplus"]["daily_calorie_target"],
            selected_target=result["personalized_summary"]["selected_calorie_target"],
        )
        db.add(history_entry)
        db.commit()

    return CalorieCalculationFullResponse(
        inputs=ProfileInputsSnapshot(
            age=age,
            gender=gender,
            height=height_cm,
            weight=weight_kg,
            target_weight=target_weight_kg,
            activity_level=activity_level,
            fitness_goal=fitness_goal,
            deficit_mode=deficit_mode,
            deficit_value=deficit_value,
            surplus_kcal=surplus_kcal,
            weekly_rate_kg=weekly_rate_kg,
            custom_bmr=custom_bmr,
            using_overrides=using_overrides,
        ),
        **result,
    )


@router.put(
    "/preferences",
    response_model=CaloriePreferencesSaveResponse,
    status_code=status.HTTP_200_OK,
    summary="Save calorie calculator preferences",
    description="Stores the authenticated user's preferred deficit mode, adjustment, surplus, weekly goal rate, and optional clinician-informed BMR.",
)
def update_calorie_preferences(
    payload: CaloriePreferencesUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.deficit_mode == "percent" and (payload.deficit_value < 5 or payload.deficit_value > 25):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Percentage deficit preference must be between 5% and 25%.",
        )
    if payload.deficit_mode == "kcal" and (payload.deficit_value < 150 or payload.deficit_value > 750):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Fixed calorie deficit preference must be between 150 and 750 kcal/day.",
        )

    pref = db.scalar(
        select(CaloriePreference).where(CaloriePreference.user_id == current_user.user_id)
    )
    if not pref:
        pref = CaloriePreference(
            user_id=current_user.user_id,
            **payload.model_dump(),
        )
        db.add(pref)
    else:
        for key, value in payload.model_dump().items():
            setattr(pref, key, value)

    db.commit()
    db.refresh(pref)
    return CaloriePreferencesSaveResponse(
        message="Calorie preferences saved successfully.",
        preferences=CaloriePreferencesReadResponse.model_validate(pref),
    )


@router.get(
    "/history",
    response_model=CalorieHistoryListResponse,
    status_code=status.HTTP_200_OK,
    summary="Retrieve user calorie calculation history",
    description="Returns past calorie calculations stored in PostgreSQL for the authenticated user.",
)
def get_calorie_history(
    limit: int = Query(default=10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(CalorieHistory)
        .where(CalorieHistory.user_id == current_user.user_id)
        .order_by(CalorieHistory.calculated_at.desc(), CalorieHistory.history_id.desc())
        .limit(limit)
    ).all()

    return CalorieHistoryListResponse(
        count=len(rows),
        history=[CalorieHistoryItemResponse.model_validate(row) for row in rows],
    )
