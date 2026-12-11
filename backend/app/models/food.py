"""Food and FavoriteFood ORM models."""

from datetime import datetime
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Food(Base):
    __tablename__ = "foods"
    __table_args__ = (
        CheckConstraint("calories >= 0", name="ck_food_calories_nonneg"),
        CheckConstraint("protein >= 0", name="ck_food_protein_nonneg"),
        CheckConstraint("carbohydrates >= 0", name="ck_food_carbs_nonneg"),
        CheckConstraint("fat >= 0", name="ck_food_fat_nonneg"),
        CheckConstraint("fiber >= 0", name="ck_food_fiber_nonneg"),
        CheckConstraint("calories_per_100g >= 0", name="ck_food_cal100_nonneg"),
        CheckConstraint("default_serving_size > 0", name="ck_food_serving_pos"),
        CheckConstraint("unit_type IN ('count', 'weight', 'volume')", name="ck_food_unit_type"),
        CheckConstraint("reference_quantity > 0", name="ck_food_ref_qty_pos"),
    )

    food_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    food_name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(60), index=True, nullable=False)

    # Legacy/default-serving columns kept compatible with Phase 3 FoodDiary
    serving_size: Mapped[str] = mapped_column(String(60), nullable=False)
    calories: Mapped[float] = mapped_column(Float, nullable=False)
    protein: Mapped[float] = mapped_column(Float, nullable=False)
    carbohydrates: Mapped[float] = mapped_column(Float, nullable=False)
    fat: Mapped[float] = mapped_column(Float, nullable=False)
    fiber: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Phase 7 standardized per-100g nutrition & serving metadata
    calories_per_100g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    protein_per_100g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    carbohydrates_per_100g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    fat_per_100g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    fiber_per_100g: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    default_serving_size: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    default_serving_unit: Mapped[str] = mapped_column(String(60), nullable=False, default="100 g")
    serving_unit: Mapped[str] = mapped_column(String(30), nullable=False, default="grams")
    unit_type: Mapped[str] = mapped_column(String(20), nullable=False, default="weight")
    reference_quantity: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    serving_options_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_vegetarian: Mapped[bool] = mapped_column(
        Boolean,
        server_default=text("true"),
        default=True,
        nullable=False,
    )
    preparation_method: Mapped[str | None] = mapped_column(String(140), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    diary_entries: Mapped[list["FoodDiary"]] = relationship(
        "FoodDiary",
        back_populates="food",
    )
    favorited_by: Mapped[list["FavoriteFood"]] = relationship(
        "FavoriteFood",
        back_populates="food",
        cascade="all, delete-orphan",
    )


class FavoriteFood(Base):
    __tablename__ = "favorite_foods"
    __table_args__ = (
        UniqueConstraint("user_id", "food_id", name="uq_favorite_user_food"),
    )

    favorite_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    food_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("foods.food_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship("User", back_populates="favorite_foods")
    food: Mapped["Food"] = relationship("Food", back_populates="favorited_by")
