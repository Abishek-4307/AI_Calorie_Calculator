"""Add calorie_preferences and calorie_history tables for Phase 5.

Revision ID: 0003_calorie_calculator_tables
Revises: 0002_auth_and_profile_fields
Create Date: 2026-12-09 11:50:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_calorie_calculator_tables"
down_revision: Union[str, Sequence[str], None] = "0002_auth_and_profile_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "calorie_preferences",
        sa.Column("preference_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("deficit_mode", sa.String(length=20), nullable=False),
        sa.Column("deficit_value", sa.Float(), nullable=False),
        sa.Column("surplus_kcal", sa.Float(), nullable=False),
        sa.Column("weekly_rate_kg", sa.Float(), nullable=False),
        sa.Column("custom_bmr", sa.Float(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("deficit_mode IN ('kcal', 'percent')", name="ck_cal_pref_deficit_mode"),
        sa.CheckConstraint("deficit_value > 0", name="ck_cal_pref_deficit_val_pos"),
        sa.CheckConstraint("surplus_kcal >= 100 AND surplus_kcal <= 500", name="ck_cal_pref_surplus_range"),
        sa.CheckConstraint(
            "weekly_rate_kg >= 0.1 AND weekly_rate_kg <= 1.0",
            name="ck_cal_pref_weekly_rate_range",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("preference_id"),
    )
    op.create_index(op.f("ix_calorie_preferences_preference_id"), "calorie_preferences", ["preference_id"], unique=False)
    op.create_index(op.f("ix_calorie_preferences_user_id"), "calorie_preferences", ["user_id"], unique=True)

    op.create_table(
        "calorie_history",
        sa.Column("history_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("gender", sa.String(length=20), nullable=False),
        sa.Column("height_cm", sa.Float(), nullable=False),
        sa.Column("weight_kg", sa.Float(), nullable=False),
        sa.Column("activity_level", sa.String(length=40), nullable=False),
        sa.Column("fitness_goal", sa.String(length=40), nullable=False),
        sa.Column("bmr", sa.Integer(), nullable=False),
        sa.Column("tdee", sa.Integer(), nullable=False),
        sa.Column("maintenance_calories", sa.Integer(), nullable=False),
        sa.Column("deficit_target", sa.Integer(), nullable=True),
        sa.Column("surplus_target", sa.Integer(), nullable=False),
        sa.Column("selected_target", sa.Integer(), nullable=True),
        sa.Column(
            "calculated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("history_id"),
    )
    op.create_index(op.f("ix_calorie_history_calculated_at"), "calorie_history", ["calculated_at"], unique=False)
    op.create_index(op.f("ix_calorie_history_history_id"), "calorie_history", ["history_id"], unique=False)
    op.create_index(op.f("ix_calorie_history_user_id"), "calorie_history", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_calorie_history_user_id"), table_name="calorie_history")
    op.drop_index(op.f("ix_calorie_history_history_id"), table_name="calorie_history")
    op.drop_index(op.f("ix_calorie_history_calculated_at"), table_name="calorie_history")
    op.drop_table("calorie_history")

    op.drop_index(op.f("ix_calorie_preferences_user_id"), table_name="calorie_preferences")
    op.drop_index(op.f("ix_calorie_preferences_preference_id"), table_name="calorie_preferences")
    op.drop_table("calorie_preferences")

