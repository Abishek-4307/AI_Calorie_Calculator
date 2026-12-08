"""
Temporary in-memory data store and security helpers for Phase 2.
PostgreSQL persistence will replace this module in Phase 3.
"""

import hashlib
import hmac
import secrets
from uuid import uuid4


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random salt."""
    salt = secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        100_000,
    )
    return f"pbkdf2_sha256${salt}${derived.hex()}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against its stored PBKDF2-HMAC-SHA256 hash."""
    try:
        algorithm, salt, hex_digest = stored_hash.split("$", 2)
        if algorithm != "pbkdf2_sha256":
            return False
        derived = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            100_000,
        )
        return hmac.compare_digest(derived.hex(), hex_digest)
    except ValueError:
        return False


# Seeded demo user for immediate login verification (password: password123)
USERS_DB: dict[str, dict] = {
    "aarav.sharma@example.com": {
        "id": "usr-demo-1",
        "full_name": "Aarav Sharma",
        "email": "aarav.sharma@example.com",
        "password_hash": hash_password("password123"),
    }
}

# Temporary in-memory user profile
PROFILE_DB: dict = {
    "name": "Aarav Sharma",
    "age": 28,
    "gender": "Male",
    "height": 176.0,
    "current_weight": 78.4,
    "target_weight": 72.0,
    "activity_level": "Moderately Active",
    "fitness_goal": "Lose Weight",
}

# Temporary in-memory dashboard summary
DASHBOARD_SAMPLE: dict = {
    "daily_calorie_target": 2150,
    "calories_consumed": 1558,
    "remaining_calories": 592,
    "protein_consumed": 116.0,
    "protein_target": 150.0,
    "carbohydrates_consumed": 172.0,
    "carbohydrate_target": 220.0,
    "fat_consumed": 48.0,
    "fat_target": 68.0,
}

# Temporary in-memory daily nutrition sample
DAILY_NUTRITION_SAMPLE: dict = {
    "calories": 1558.0,
    "calorie_target": 2150.0,
    "protein": 116.0,
    "protein_target": 150.0,
    "carbohydrates": 172.0,
    "carbohydrate_target": 220.0,
    "fat": 48.0,
    "fat_target": 68.0,
    "fiber": 21.0,
    "fiber_target": 32.0,
    "water": 2.3,
    "water_target": 3.2,
    "note": "Sample daily nutrition figures for Phase 2. Real nutrient calculation engine arrives in later phases.",
}

# Sample calorie calculation presets (Phase 2 mock preview; actual engine in Phase 5)
CALORIE_SAMPLE_PRESETS: dict[str, dict] = {
    "Sedentary": {"bmr": 1740, "tdee": 2088, "maintenance": 2090, "deficit": 1590, "surplus": 2390},
    "Lightly Active": {"bmr": 1740, "tdee": 2392, "maintenance": 2390, "deficit": 1890, "surplus": 2690},
    "Moderately Active": {"bmr": 1740, "tdee": 2650, "maintenance": 2650, "deficit": 2150, "surplus": 2950},
    "Very Active": {"bmr": 1740, "tdee": 3000, "maintenance": 3000, "deficit": 2500, "surplus": 3300},
    "Extremely Active": {"bmr": 1740, "tdee": 3305, "maintenance": 3305, "deficit": 2805, "surplus": 3605},
}

# Temporary in-memory food database
FOODS_DB: list[dict] = [
    {
        "id": "food-1",
        "name": "Grilled Chicken Breast",
        "category": "Meat and Fish",
        "serving_size": "150g",
        "calories": 248.0,
        "protein": 46.0,
        "carbohydrates": 0.0,
        "fat": 5.4,
        "fiber": 0.0,
    },
    {
        "id": "food-2",
        "name": "Paneer Tikka Bowl",
        "category": "Indian Food",
        "serving_size": "180g",
        "calories": 320.0,
        "protein": 22.0,
        "carbohydrates": 11.0,
        "fat": 21.0,
        "fiber": 2.5,
    },
    {
        "id": "food-3",
        "name": "Dal Tadka with 1 Roti",
        "category": "Indian Food",
        "serving_size": "1 bowl + 1 roti",
        "calories": 295.0,
        "protein": 13.0,
        "carbohydrates": 44.0,
        "fat": 7.5,
        "fiber": 8.0,
    },
    {
        "id": "food-4",
        "name": "Masala Dosa (Light Oil)",
        "category": "Indian Food",
        "serving_size": "1 dosa (165g)",
        "calories": 340.0,
        "protein": 8.0,
        "carbohydrates": 54.0,
        "fat": 10.0,
        "fiber": 4.2,
    },
    {
        "id": "food-5",
        "name": "Idli with Sambar",
        "category": "Indian Food",
        "serving_size": "3 idlis + 1 cup sambar",
        "calories": 270.0,
        "protein": 10.0,
        "carbohydrates": 50.0,
        "fat": 3.2,
        "fiber": 5.5,
    },
    {
        "id": "food-6",
        "name": "Greek Yogurt (Plain, Low-Fat)",
        "category": "Dairy",
        "serving_size": "170g cup",
        "calories": 110.0,
        "protein": 18.0,
        "carbohydrates": 6.0,
        "fat": 1.5,
        "fiber": 0.0,
    },
    {
        "id": "food-7",
        "name": "Boiled Whole Eggs",
        "category": "Eggs",
        "serving_size": "2 large eggs",
        "calories": 155.0,
        "protein": 13.0,
        "carbohydrates": 1.1,
        "fat": 10.6,
        "fiber": 0.0,
    },
    {
        "id": "food-8",
        "name": "Egg White Omelette",
        "category": "Eggs",
        "serving_size": "4 egg whites + veggies",
        "calories": 112.0,
        "protein": 18.0,
        "carbohydrates": 4.0,
        "fat": 2.2,
        "fiber": 1.5,
    },
    {
        "id": "food-9",
        "name": "Cooked Brown Rice",
        "category": "Rice and Cereals",
        "serving_size": "1 cup (195g)",
        "calories": 216.0,
        "protein": 5.0,
        "carbohydrates": 45.0,
        "fat": 1.8,
        "fiber": 3.5,
    },
    {
        "id": "food-10",
        "name": "Rolled Oats Porridge",
        "category": "Rice and Cereals",
        "serving_size": "60g dry oats",
        "calories": 230.0,
        "protein": 8.0,
        "carbohydrates": 40.0,
        "fat": 4.2,
        "fiber": 6.0,
    },
    {
        "id": "food-11",
        "name": "Baked Atlantic Salmon",
        "category": "Meat and Fish",
        "serving_size": "140g fillet",
        "calories": 290.0,
        "protein": 31.0,
        "carbohydrates": 0.0,
        "fat": 17.5,
        "fiber": 0.0,
    },
    {
        "id": "food-12",
        "name": "Fresh Banana",
        "category": "Fruits",
        "serving_size": "1 medium (118g)",
        "calories": 105.0,
        "protein": 1.3,
        "carbohydrates": 27.0,
        "fat": 0.4,
        "fiber": 3.1,
    },
    {
        "id": "food-13",
        "name": "Mixed Berries Cup",
        "category": "Fruits",
        "serving_size": "150g",
        "calories": 78.0,
        "protein": 1.2,
        "carbohydrates": 18.0,
        "fat": 0.5,
        "fiber": 4.5,
    },
    {
        "id": "food-14",
        "name": "Steamed Broccoli & Beans",
        "category": "Vegetables",
        "serving_size": "180g",
        "calories": 62.0,
        "protein": 4.8,
        "carbohydrates": 11.5,
        "fat": 0.6,
        "fiber": 5.2,
    },
    {
        "id": "food-15",
        "name": "Spinach Avocado Salad",
        "category": "Vegetables",
        "serving_size": "200g bowl",
        "calories": 185.0,
        "protein": 5.4,
        "carbohydrates": 12.0,
        "fat": 14.0,
        "fiber": 6.8,
    },
    {
        "id": "food-16",
        "name": "Low-Fat Cottage Cheese (Paneer)",
        "category": "Dairy",
        "serving_size": "100g",
        "calories": 168.0,
        "protein": 20.0,
        "carbohydrates": 3.5,
        "fat": 8.2,
        "fiber": 0.0,
    },
    {
        "id": "food-17",
        "name": "Roasted Almonds",
        "category": "Snacks",
        "serving_size": "28g (23 almonds)",
        "calories": 164.0,
        "protein": 6.0,
        "carbohydrates": 6.0,
        "fat": 14.2,
        "fiber": 3.5,
    },
    {
        "id": "food-18",
        "name": "Peanut Butter Whole Wheat Toast",
        "category": "Snacks",
        "serving_size": "1 slice + 1 tbsp",
        "calories": 195.0,
        "protein": 8.0,
        "carbohydrates": 19.0,
        "fat": 9.8,
        "fiber": 3.2,
    },
]


def generate_id(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:8]}"

