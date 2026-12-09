"""ORM models for saved calorie calculator preferences and calculation history."""

from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class CaloriePreference(Base):
    __tablename__ = "calorie_preferences"
    __table_args__ = (
        CheckConstraint("deficit_mode IN ('kcal', 'percent')", name="ck_cal_pref_deficit_mode"),
        CheckConstraint("deficit_value > 0", name="ck_cal_pref_deficit_val_pos"),
        CheckConstraint("surplus_kcal >= 100 AND surplus_kcal <= 500", name="ck_cal_pref_surplus_range"),
        CheckConstraint(
            "weekly_rate_kg >= 0.1 AND weekly_rate_kg <= 1.0",
            name="ck_cal_pref_weekly_rate_range",
        ),
    )

    preference_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    deficit_mode: Mapped[str] = mapped_column(String(20), default="kcal", nullable=False)
    deficit_value: Mapped[float] = mapped_column(Float, default=500.0, nullable=False)
    surplus_kcal: Mapped[float] = mapped_column(Float, default=300.0, nullable=False)
    weekly_rate_kg: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    custom_bmr: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship("User", back_populates="calorie_preference")


class CalorieHistory(Base):
    __tablename__ = "calorie_history"

    history_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[str] = mapped_column(String(20), nullable=False)
    height_cm: Mapped[float] = mapped_column(Float, nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    activity_level: Mapped[str] = mapped_column(String(40), nullable=False)
    fitness_goal: Mapped[str] = mapped_column(String(40), nullable=False)
    bmr: Mapped[int] = mapped_column(Integer, nullable=False)
    tdee: Mapped[int] = mapped_column(Integer, nullable=False)
    maintenance_calories: Mapped[int] = mapped_column(Integer, nullable=False)
    deficit_target: Mapped[int | None] = mapped_column(Integer, nullable=True)
    surplus_target: Mapped[int] = mapped_column(Integer, nullable=False)
    selected_target: Mapped[int | None] = mapped_column(Integer, nullable=True)
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        index=True,
        nullable=False,
    )

    user: Mapped["User"] = relationship("User", back_populates="calorie_history")

