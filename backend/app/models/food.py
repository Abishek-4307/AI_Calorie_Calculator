"""Food ORM model."""

from sqlalchemy import CheckConstraint, Float, Integer, String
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
    )

    food_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    food_name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    serving_size: Mapped[str] = mapped_column(String(60), nullable=False)
    calories: Mapped[float] = mapped_column(Float, nullable=False)
    protein: Mapped[float] = mapped_column(Float, nullable=False)
    carbohydrates: Mapped[float] = mapped_column(Float, nullable=False)
    fat: Mapped[float] = mapped_column(Float, nullable=False)
    fiber: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    diary_entries: Mapped[list["FoodDiary"]] = relationship(
        "FoodDiary",
        back_populates="food",
    )

