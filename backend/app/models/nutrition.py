"""SQLAlchemy ORM models for NutritionGoal, NutritionHistory, and daily WaterLog."""

from datetime import date, datetime
from sqlalchemy import CheckConstraint, Date, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class NutritionGoal(Base):
    __tablename__ = "nutrition_goals"
    __table_args__ = (
        CheckConstraint("daily_calories > 0", name="ck_nutrition_goal_cal_pos"),
        CheckConstraint("protein_grams >= 0", name="ck_nutrition_goal_protein_nonneg"),
        CheckConstraint("carbohydrates_grams >= 0", name="ck_nutrition_goal_carbs_nonneg"),
        CheckConstraint("fat_grams >= 0", name="ck_nutrition_goal_fat_nonneg"),
        CheckConstraint("fiber_grams >= 0", name="ck_nutrition_goal_fiber_nonneg"),
        CheckConstraint("water_liters > 0", name="ck_nutrition_goal_water_pos"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    plan_type: Mapped[str] = mapped_column(String(40), default="Balanced Diet", nullable=False)
    daily_calories: Mapped[int] = mapped_column(Integer, nullable=False)
    protein_grams: Mapped[float] = mapped_column(Float, nullable=False)
    carbohydrates_grams: Mapped[float] = mapped_column(Float, nullable=False)
    fat_grams: Mapped[float] = mapped_column(Float, nullable=False)
    fiber_grams: Mapped[float] = mapped_column(Float, nullable=False)
    water_liters: Mapped[float] = mapped_column(Float, nullable=False)
    protein_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    carbohydrates_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    fat_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    protein_g_per_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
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

    user: Mapped["User"] = relationship("User", back_populates="nutrition_goal")


class NutritionHistory(Base):
    __tablename__ = "nutrition_history"

    history_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    plan_type: Mapped[str] = mapped_column(String(40), nullable=False)
    fitness_goal: Mapped[str] = mapped_column(String(40), nullable=False)
    daily_calories: Mapped[int] = mapped_column(Integer, nullable=False)
    protein_grams: Mapped[float] = mapped_column(Float, nullable=False)
    carbohydrates_grams: Mapped[float] = mapped_column(Float, nullable=False)
    fat_grams: Mapped[float] = mapped_column(Float, nullable=False)
    fiber_grams: Mapped[float] = mapped_column(Float, nullable=False)
    water_liters: Mapped[float] = mapped_column(Float, nullable=False)
    protein_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    carbohydrates_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    fat_percentage: Mapped[float] = mapped_column(Float, nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
        nullable=False,
    )

    user: Mapped["User"] = relationship("User", back_populates="nutrition_history")


class WaterLog(Base):
    __tablename__ = "water_logs"
    __table_args__ = (
        CheckConstraint("amount_liters > 0", name="ck_water_log_amount_pos"),
    )

    log_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    amount_liters: Mapped[float] = mapped_column(Float, nullable=False)
    logged_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    logged_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship("User", back_populates="water_logs")

