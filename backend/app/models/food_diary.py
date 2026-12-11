"""FoodDiary ORM model extended for Phase 10 gram-based tracking, snapshots, sources, and timestamps."""

from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class FoodDiary(Base):
    __tablename__ = "food_diary"
    __table_args__ = (
        CheckConstraint(
            "meal_type IN ('Breakfast', 'Lunch', 'Evening Snacks', 'Dinner')",
            name="ck_food_diary_meal_type",
        ),
        CheckConstraint("quantity > 0", name="ck_food_diary_quantity_pos"),
        CheckConstraint("quantity_grams > 0", name="ck_food_diary_quantity_grams_pos"),
        CheckConstraint("total_calories >= 0", name="ck_food_diary_calories_nonneg"),
        CheckConstraint(
            "source IN ('manual_search', 'ai_food_scanner', 'custom_food_entry')",
            name="ck_food_diary_source",
        ),
    )

    entry_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    food_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("foods.food_id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    meal_type: Mapped[str] = mapped_column(String(30), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    quantity_grams: Mapped[float] = mapped_column(Float, nullable=False, default=100.0)
    unit_quantity: Mapped[float | None] = mapped_column(Float, nullable=True)
    unit_name: Mapped[str | None] = mapped_column(String(30), nullable=True)
    food_name_snapshot: Mapped[str] = mapped_column(String(120), nullable=False)
    serving_size_snapshot: Mapped[str] = mapped_column(String(60), nullable=False)
    total_calories: Mapped[float] = mapped_column(Float, nullable=False)
    total_protein: Mapped[float] = mapped_column(Float, nullable=False)
    total_carbohydrates: Mapped[float] = mapped_column(Float, nullable=False)
    total_fat: Mapped[float] = mapped_column(Float, nullable=False)
    total_fiber: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="manual_search")
    consumed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship("User", back_populates="diary_entries")
    food: Mapped["Food"] = relationship("Food", back_populates="diary_entries")
