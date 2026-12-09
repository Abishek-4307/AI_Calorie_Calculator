"""Add nutrition_goals, nutrition_history, and water_logs tables for Phase 6.

Revision ID: 0004_nutrition_and_water
Revises: 0003_calorie_calculator_tables
Create Date: 2026-12-09 12:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_nutrition_and_water"
down_revision: Union[str, Sequence[str], None] = "0003_calorie_calculator_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "nutrition_goals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("plan_type", sa.String(length=40), nullable=False),
        sa.Column("daily_calories", sa.Integer(), nullable=False),
        sa.Column("protein_grams", sa.Float(), nullable=False),
        sa.Column("carbohydrates_grams", sa.Float(), nullable=False),
        sa.Column("fat_grams", sa.Float(), nullable=False),
        sa.Column("fiber_grams", sa.Float(), nullable=False),
        sa.Column("water_liters", sa.Float(), nullable=False),
        sa.Column("protein_percentage", sa.Float(), nullable=False),
        sa.Column("carbohydrates_percentage", sa.Float(), nullable=False),
        sa.Column("fat_percentage", sa.Float(), nullable=False),
        sa.Column("protein_g_per_kg", sa.Float(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("daily_calories > 0", name="ck_nutrition_goal_cal_pos"),
        sa.CheckConstraint("protein_grams >= 0", name="ck_nutrition_goal_protein_nonneg"),
        sa.CheckConstraint("carbohydrates_grams >= 0", name="ck_nutrition_goal_carbs_nonneg"),
        sa.CheckConstraint("fat_grams >= 0", name="ck_nutrition_goal_fat_nonneg"),
        sa.CheckConstraint("fiber_grams >= 0", name="ck_nutrition_goal_fiber_nonneg"),
        sa.CheckConstraint("water_liters > 0", name="ck_nutrition_goal_water_pos"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_nutrition_goals_id"), "nutrition_goals", ["id"], unique=False)
    op.create_index(op.f("ix_nutrition_goals_user_id"), "nutrition_goals", ["user_id"], unique=True)

    op.create_table(
        "nutrition_history",
        sa.Column("history_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("plan_type", sa.String(length=40), nullable=False),
        sa.Column("fitness_goal", sa.String(length=40), nullable=False),
        sa.Column("daily_calories", sa.Integer(), nullable=False),
        sa.Column("protein_grams", sa.Float(), nullable=False),
        sa.Column("carbohydrates_grams", sa.Float(), nullable=False),
        sa.Column("fat_grams", sa.Float(), nullable=False),
        sa.Column("fiber_grams", sa.Float(), nullable=False),
        sa.Column("water_liters", sa.Float(), nullable=False),
        sa.Column("protein_percentage", sa.Float(), nullable=False),
        sa.Column("carbohydrates_percentage", sa.Float(), nullable=False),
        sa.Column("fat_percentage", sa.Float(), nullable=False),
        sa.Column(
            "calculated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("history_id"),
    )
    op.create_index(op.f("ix_nutrition_history_calculated_at"), "nutrition_history", ["calculated_at"], unique=False)
    op.create_index(op.f("ix_nutrition_history_history_id"), "nutrition_history", ["history_id"], unique=False)
    op.create_index(op.f("ix_nutrition_history_user_id"), "nutrition_history", ["user_id"], unique=False)

    op.create_table(
        "water_logs",
        sa.Column("log_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("amount_liters", sa.Float(), nullable=False),
        sa.Column("logged_date", sa.Date(), nullable=False),
        sa.Column(
            "logged_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("amount_liters > 0", name="ck_water_log_amount_pos"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("log_id"),
    )
    op.create_index(op.f("ix_water_logs_log_id"), "water_logs", ["log_id"], unique=False)
    op.create_index(op.f("ix_water_logs_logged_date"), "water_logs", ["logged_date"], unique=False)
    op.create_index(op.f("ix_water_logs_user_id"), "water_logs", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_water_logs_user_id"), table_name="water_logs")
    op.drop_index(op.f("ix_water_logs_logged_date"), table_name="water_logs")
    op.drop_index(op.f("ix_water_logs_log_id"), table_name="water_logs")
    op.drop_table("water_logs")

    op.drop_index(op.f("ix_nutrition_history_user_id"), table_name="nutrition_history")
    op.drop_index(op.f("ix_nutrition_history_history_id"), table_name="nutrition_history")
    op.drop_index(op.f("ix_nutrition_history_calculated_at"), table_name="nutrition_history")
    op.drop_table("nutrition_history")

    op.drop_index(op.f("ix_nutrition_goals_user_id"), table_name="nutrition_goals")
    op.drop_index(op.f("ix_nutrition_goals_id"), table_name="nutrition_goals")
    op.drop_table("nutrition_goals")
