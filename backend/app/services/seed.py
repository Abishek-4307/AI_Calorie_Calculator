"""
Idempotent database seeding helpers for 120+ Indian & global foods and demo user.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.food import Food
from app.models.profile import UserProfile
from app.models.user import User
from app.models.weight_history import WeightHistory
from app.services.food_dataset import FOOD_DATASET_100_PLUS
from app.services.security import hash_password


def seed_foods(db: Session) -> int:
    """
    Idempotently seed all 120+ foods and backfill Phase 7 per-100g fields
    on existing rows without deleting or duplicating records.
    """
    existing_by_name = {
        food.food_name.lower(): food
        for food in db.scalars(select(Food)).all()
    }

    # Normalize legacy Phase 3 placeholder names safely if unreferenced duplicate doesn't exist
    legacy_renames = {
        "rice": "White Rice",
        "channa": "Black Channa",
        "steamed broccoli": "Broccoli",
    }
    for old_lower, new_name in legacy_renames.items():
        if old_lower in existing_by_name and new_name.lower() not in existing_by_name:
            old_row = existing_by_name.pop(old_lower)
            old_row.food_name = new_name
            existing_by_name[new_name.lower()] = old_row

    added = 0
    updated = 0
    for item in FOOD_DATASET_100_PLUS:
        key = item["food_name"].lower()
        existing = existing_by_name.get(key)
        if existing is None:
            new_food = Food(**item)
            db.add(new_food)
            existing_by_name[key] = new_food
            added += 1
        elif not existing.serving_options_json or existing.calories_per_100g == 0:
            # Backfill Phase 7 per-100g metadata onto pre-Phase-7 rows cleanly
            for field, value in item.items():
                setattr(existing, field, value)
            updated += 1
        elif (
            existing.serving_unit != item["serving_unit"]
            or existing.unit_type != item["unit_type"]
            or existing.reference_quantity != item["reference_quantity"]
        ):
            # Sync unit-based manual food metadata without overwriting nutrition values
            existing.serving_unit = item["serving_unit"]
            existing.unit_type = item["unit_type"]
            existing.reference_quantity = item["reference_quantity"]
            updated += 1

    if added or updated:
        db.commit()
    return added


def ensure_demo_user_and_defaults(db: Session) -> User:
    """Ensure the demo user exists for quick testing."""
    demo_email = "aarav.sharma@example.com"
    user = db.scalar(select(User).where(User.email == demo_email))
    if not user:
        user = User(
            full_name="Aarav Sharma",
            email=demo_email,
            password_hash=hash_password("password123"),
        )
        db.add(user)
        db.flush()

        profile = UserProfile(
            user_id=user.user_id,
            age=28,
            gender="Male",
            height=176.0,
            current_weight=78.4,
            target_weight=72.0,
            activity_level="Moderately Active",
            fitness_goal="Lose Weight",
        )
        db.add(profile)

        db.add_all(
            [
                WeightHistory(user_id=user.user_id, weight=80.2),
                WeightHistory(user_id=user.user_id, weight=79.5),
                WeightHistory(user_id=user.user_id, weight=78.4),
            ]
        )
        db.commit()
        db.refresh(user)
    return user
