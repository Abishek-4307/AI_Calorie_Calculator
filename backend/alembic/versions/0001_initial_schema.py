"""Initial PostgreSQL schema for NutriPulse Phase 3.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-09 11:10:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("user_id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_user_id"), "users", ["user_id"], unique=False)

    op.create_table(
        "foods",
        sa.Column("food_id", sa.Integer(), nullable=False),
        sa.Column("food_name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False),
        sa.Column("serving_size", sa.String(length=60), nullable=False),
        sa.Column("calories", sa.Float(), nullable=False),
        sa.Column("protein", sa.Float(), nullable=False),
        sa.Column("carbohydrates", sa.Float(), nullable=False),
        sa.Column("fat", sa.Float(), nullable=False),
        sa.Column("fiber", sa.Float(), nullable=False),
        sa.CheckConstraint("calories >= 0", name="ck_food_calories_nonneg"),
        sa.CheckConstraint("protein >= 0", name="ck_food_protein_nonneg"),
        sa.CheckConstraint("carbohydrates >= 0", name="ck_food_carbs_nonneg"),
        sa.CheckConstraint("fat >= 0", name="ck_food_fat_nonneg"),
        sa.CheckConstraint("fiber >= 0", name="ck_food_fiber_nonneg"),
        sa.PrimaryKeyConstraint("food_id"),
    )
    op.create_index(op.f("ix_foods_category"), "foods", ["category"], unique=False)
    op.create_index(op.f("ix_foods_food_id"), "foods", ["food_id"], unique=False)
    op.create_index(op.f("ix_foods_food_name"), "foods", ["food_name"], unique=True)

    op.create_table(
        "user_profiles",
        sa.Column("profile_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("gender", sa.String(length=20), nullable=False),
        sa.Column("height", sa.Float(), nullable=False),
        sa.Column("current_weight", sa.Float(), nullable=False),
        sa.Column("target_weight", sa.Float(), nullable=False),
        sa.Column("activity_level", sa.String(length=40), nullable=False),
        sa.Column("fitness_goal", sa.String(length=40), nullable=False),
        sa.CheckConstraint("age >= 12 AND age <= 100", name="ck_profile_age_range"),
        sa.CheckConstraint("height >= 100 AND height <= 250", name="ck_profile_height_range"),
        sa.CheckConstraint("current_weight > 0", name="ck_profile_current_weight_pos"),
        sa.CheckConstraint("target_weight > 0", name="ck_profile_target_weight_pos"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("profile_id"),
    )
    op.create_index(op.f("ix_user_profiles_profile_id"), "user_profiles", ["profile_id"], unique=False)
    op.create_index(op.f("ix_user_profiles_user_id"), "user_profiles", ["user_id"], unique=True)

    op.create_table(
        "food_diary",
        sa.Column("entry_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("food_id", sa.Integer(), nullable=False),
        sa.Column("meal_type", sa.String(length=30), nullable=False),
        sa.Column("quantity", sa.Float(), nullable=False),
        sa.Column("food_name_snapshot", sa.String(length=120), nullable=False),
        sa.Column("serving_size_snapshot", sa.String(length=60), nullable=False),
        sa.Column("total_calories", sa.Float(), nullable=False),
        sa.Column("total_protein", sa.Float(), nullable=False),
        sa.Column("total_carbohydrates", sa.Float(), nullable=False),
        sa.Column("total_fat", sa.Float(), nullable=False),
        sa.Column("total_fiber", sa.Float(), nullable=False),
        sa.Column(
            "consumed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "meal_type IN ('Breakfast', 'Lunch', 'Evening Snacks', 'Dinner')",
            name="ck_food_diary_meal_type",
        ),
        sa.CheckConstraint("quantity > 0", name="ck_food_diary_quantity_pos"),
        sa.CheckConstraint("total_calories >= 0", name="ck_food_diary_calories_nonneg"),
        sa.ForeignKeyConstraint(["food_id"], ["foods.food_id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("entry_id"),
    )
    op.create_index(op.f("ix_food_diary_consumed_at"), "food_diary", ["consumed_at"], unique=False)
    op.create_index(op.f("ix_food_diary_entry_id"), "food_diary", ["entry_id"], unique=False)
    op.create_index(op.f("ix_food_diary_food_id"), "food_diary", ["food_id"], unique=False)
    op.create_index(op.f("ix_food_diary_user_id"), "food_diary", ["user_id"], unique=False)

    op.create_table(
        "weight_history",
        sa.Column("record_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.Column(
            "recorded_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint("weight > 0", name="ck_weight_history_pos"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("record_id"),
    )
    op.create_index(op.f("ix_weight_history_record_id"), "weight_history", ["record_id"], unique=False)
    op.create_index(op.f("ix_weight_history_recorded_at"), "weight_history", ["recorded_at"], unique=False)
    op.create_index(op.f("ix_weight_history_user_id"), "weight_history", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_weight_history_user_id"), table_name="weight_history")
    op.drop_index(op.f("ix_weight_history_recorded_at"), table_name="weight_history")
    op.drop_index(op.f("ix_weight_history_record_id"), table_name="weight_history")
    op.drop_table("weight_history")

    op.drop_index(op.f("ix_food_diary_user_id"), table_name="food_diary")
    op.drop_index(op.f("ix_food_diary_food_id"), table_name="food_diary")
    op.drop_index(op.f("ix_food_diary_entry_id"), table_name="food_diary")
    op.drop_index(op.f("ix_food_diary_consumed_at"), table_name="food_diary")
    op.drop_table("food_diary")

    op.drop_index(op.f("ix_user_profiles_user_id"), table_name="user_profiles")
    op.drop_index(op.f("ix_user_profiles_profile_id"), table_name="user_profiles")
    op.drop_table("user_profiles")

    op.drop_index(op.f("ix_foods_food_name"), table_name="foods")
    op.drop_index(op.f("ix_foods_food_id"), table_name="foods")
    op.drop_index(op.f("ix_foods_category"), table_name="foods")
    op.drop_table("foods")

    op.drop_index(op.f("ix_users_user_id"), table_name="users")
    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_table("users")

