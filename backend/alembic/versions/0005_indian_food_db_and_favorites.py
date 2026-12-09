"""Upgrade foods table with per-100g nutrition and add favorite_foods table for Phase 7.

Revision ID: 0005_food_db_and_favorites
Revises: 0004_nutrition_and_water
Create Date: 2026-12-09 20:55:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0005_food_db_and_favorites"
down_revision: Union[str, Sequence[str], None] = "0004_nutrition_and_water"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("foods", sa.Column("calories_per_100g", sa.Float(), server_default="0", nullable=False))
    op.add_column("foods", sa.Column("protein_per_100g", sa.Float(), server_default="0", nullable=False))
    op.add_column("foods", sa.Column("carbohydrates_per_100g", sa.Float(), server_default="0", nullable=False))
    op.add_column("foods", sa.Column("fat_per_100g", sa.Float(), server_default="0", nullable=False))
    op.add_column("foods", sa.Column("fiber_per_100g", sa.Float(), server_default="0", nullable=False))
    op.add_column("foods", sa.Column("default_serving_size", sa.Float(), server_default="100", nullable=False))
    op.add_column("foods", sa.Column("default_serving_unit", sa.String(length=60), server_default="100 g", nullable=False))
    op.add_column("foods", sa.Column("serving_options_json", sa.Text(), nullable=True))
    op.add_column("foods", sa.Column("is_vegetarian", sa.Boolean(), server_default=sa.text("true"), nullable=False))
    op.add_column("foods", sa.Column("preparation_method", sa.String(length=140), nullable=True))
    op.add_column(
        "foods",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
    )

    # Backfill per-100g values for any existing rows using their default serving values
    op.execute(
        """
        UPDATE foods
        SET calories_per_100g = calories,
            protein_per_100g = protein,
            carbohydrates_per_100g = carbohydrates,
            fat_per_100g = fat,
            fiber_per_100g = fiber,
            default_serving_unit = serving_size
        WHERE calories_per_100g = 0
        """
    )

    op.create_table(
        "favorite_foods",
        sa.Column("favorite_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("food_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["food_id"], ["foods.food_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("favorite_id"),
        sa.UniqueConstraint("user_id", "food_id", name="uq_favorite_user_food"),
    )
    op.create_index(op.f("ix_favorite_foods_favorite_id"), "favorite_foods", ["favorite_id"], unique=False)
    op.create_index(op.f("ix_favorite_foods_food_id"), "favorite_foods", ["food_id"], unique=False)
    op.create_index(op.f("ix_favorite_foods_user_id"), "favorite_foods", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_favorite_foods_user_id"), table_name="favorite_foods")
    op.drop_index(op.f("ix_favorite_foods_food_id"), table_name="favorite_foods")
    op.drop_index(op.f("ix_favorite_foods_favorite_id"), table_name="favorite_foods")
    op.drop_table("favorite_foods")

    op.drop_column("foods", "created_at")
    op.drop_column("foods", "preparation_method")
    op.drop_column("foods", "is_vegetarian")
    op.drop_column("foods", "serving_options_json")
    op.drop_column("foods", "default_serving_unit")
    op.drop_column("foods", "default_serving_size")
    op.drop_column("foods", "fiber_per_100g")
    op.drop_column("foods", "fat_per_100g")
    op.drop_column("foods", "carbohydrates_per_100g")
    op.drop_column("foods", "protein_per_100g")
    op.drop_column("foods", "calories_per_100g")
