"""
Idempotent database seeding helpers for sample foods (and demo user for Phase 3 testing).
Approximate nutritional values are sourced from standard USDA / IFCT (Indian Food Composition Tables)
references per stated serving size.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.food import Food
from app.models.profile import UserProfile
from app.models.user import User
from app.models.weight_history import WeightHistory
from app.services.security import hash_password

SAMPLE_FOOD_SEED = [
    {
        "food_name": "Idli",
        "category": "Indian Food",
        "serving_size": "2 pieces (120g)",
        "calories": 156.0,
        "protein": 4.8,
        "carbohydrates": 30.0,
        "fat": 1.2,
        "fiber": 2.0,
    },
    {
        "food_name": "Dosa",
        "category": "Indian Food",
        "serving_size": "1 plain dosa (100g)",
        "calories": 168.0,
        "protein": 4.2,
        "carbohydrates": 29.0,
        "fat": 3.8,
        "fiber": 1.8,
    },
    {
        "food_name": "Rice",
        "category": "Rice and Cereals",
        "serving_size": "1 cup cooked (158g)",
        "calories": 205.0,
        "protein": 4.3,
        "carbohydrates": 44.5,
        "fat": 0.4,
        "fiber": 0.6,
    },
    {
        "food_name": "Chapati",
        "category": "Indian Food",
        "serving_size": "1 medium roti (40g)",
        "calories": 120.0,
        "protein": 3.5,
        "carbohydrates": 22.0,
        "fat": 1.8,
        "fiber": 3.2,
    },
    {
        "food_name": "Boiled Egg",
        "category": "Eggs",
        "serving_size": "1 large egg (50g)",
        "calories": 78.0,
        "protein": 6.3,
        "carbohydrates": 0.6,
        "fat": 5.3,
        "fiber": 0.0,
    },
    {
        "food_name": "Banana",
        "category": "Fruits",
        "serving_size": "1 medium (118g)",
        "calories": 105.0,
        "protein": 1.3,
        "carbohydrates": 27.0,
        "fat": 0.4,
        "fiber": 3.1,
    },
    {
        "food_name": "Apple",
        "category": "Fruits",
        "serving_size": "1 medium (182g)",
        "calories": 95.0,
        "protein": 0.5,
        "carbohydrates": 25.0,
        "fat": 0.3,
        "fiber": 4.4,
    },
    {
        "food_name": "Milk",
        "category": "Dairy",
        "serving_size": "1 cup toned (250ml)",
        "calories": 150.0,
        "protein": 8.0,
        "carbohydrates": 12.0,
        "fat": 7.5,
        "fiber": 0.0,
    },
    {
        "food_name": "Curd",
        "category": "Dairy",
        "serving_size": "1 bowl (150g)",
        "calories": 98.0,
        "protein": 5.5,
        "carbohydrates": 7.0,
        "fat": 5.0,
        "fiber": 0.0,
    },
    {
        "food_name": "Sambar",
        "category": "Indian Food",
        "serving_size": "1 bowl (200ml)",
        "calories": 130.0,
        "protein": 5.8,
        "carbohydrates": 19.0,
        "fat": 3.2,
        "fiber": 4.5,
    },
    {
        "food_name": "Channa",
        "category": "Indian Food",
        "serving_size": "1 cup cooked masala (160g)",
        "calories": 240.0,
        "protein": 11.5,
        "carbohydrates": 36.0,
        "fat": 5.5,
        "fiber": 9.0,
    },
    {
        "food_name": "Chicken Breast",
        "category": "Meat and Fish",
        "serving_size": "150g grilled",
        "calories": 248.0,
        "protein": 46.0,
        "carbohydrates": 0.0,
        "fat": 5.4,
        "fiber": 0.0,
    },
    {
        "food_name": "Paneer",
        "category": "Dairy",
        "serving_size": "100g",
        "calories": 265.0,
        "protein": 18.3,
        "carbohydrates": 3.6,
        "fat": 20.8,
        "fiber": 0.0,
    },
    {
        "food_name": "Biryani",
        "category": "Indian Food",
        "serving_size": "1 plate (280g)",
        "calories": 420.0,
        "protein": 22.0,
        "carbohydrates": 48.0,
        "fat": 15.0,
        "fiber": 2.8,
    },
    {
        "food_name": "Rolled Oats",
        "category": "Rice and Cereals",
        "serving_size": "60g dry",
        "calories": 230.0,
        "protein": 8.0,
        "carbohydrates": 40.0,
        "fat": 4.2,
        "fiber": 6.0,
    },
    {
        "food_name": "Steamed Broccoli",
        "category": "Vegetables",
        "serving_size": "150g",
        "calories": 52.0,
        "protein": 3.6,
        "carbohydrates": 10.8,
        "fat": 0.6,
        "fiber": 4.9,
    },
    {
        "food_name": "Roasted Almonds",
        "category": "Snacks",
        "serving_size": "28g (23 almonds)",
        "calories": 164.0,
        "protein": 6.0,
        "carbohydrates": 6.0,
        "fat": 14.2,
        "fiber": 3.5,
    },
]


def seed_foods(db: Session) -> int:
    """Insert sample food records if they do not already exist (idempotent)."""
    existing_names = set(db.scalars(select(Food.food_name)).all())
    added = 0
    for item in SAMPLE_FOOD_SEED:
        if item["food_name"] not in existing_names:
            db.add(Food(**item))
            existing_names.add(item["food_name"])
            added += 1
    if added:
        db.commit()
    return added


def ensure_demo_user_and_defaults(db: Session) -> User:
    """Ensure the demo user exists for single-user Phase 3 testing without JWT."""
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

