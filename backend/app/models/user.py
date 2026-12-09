"""User ORM model."""

from datetime import datetime
from sqlalchemy import Boolean, DateTime, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        server_default=text("true"),
        default=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    profile: Mapped["UserProfile | None"] = relationship(
        "UserProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    diary_entries: Mapped[list["FoodDiary"]] = relationship(
        "FoodDiary",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    weight_records: Mapped[list["WeightHistory"]] = relationship(
        "WeightHistory",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    calorie_preference: Mapped["CaloriePreference | None"] = relationship(
        "CaloriePreference",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    calorie_history: Mapped[list["CalorieHistory"]] = relationship(
        "CalorieHistory",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    nutrition_goal: Mapped["NutritionGoal | None"] = relationship(
        "NutritionGoal",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    nutrition_history: Mapped[list["NutritionHistory"]] = relationship(
        "NutritionHistory",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    water_logs: Mapped[list["WaterLog"]] = relationship(
        "WaterLog",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    favorite_foods: Mapped[list["FavoriteFood"]] = relationship(
        "FavoriteFood",
        back_populates="user",
        cascade="all, delete-orphan",
    )
