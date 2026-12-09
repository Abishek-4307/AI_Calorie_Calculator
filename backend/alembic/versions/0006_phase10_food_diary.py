"""Extend food_diary with quantity_grams, source, created_at, updated_at for Phase 10.

Revision ID: 0006_phase10_food_diary
Revises: 0005_food_db_and_favorites
Create Date: 2026-12-09 21:25:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0006_phase10_food_diary"
down_revision: Union[str, Sequence[str], None] = "0005_food_db_and_favorites"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("food_diary") as batch_op:
        batch_op.add_column(
            sa.Column("quantity_grams", sa.Float(), server_default="100.0", nullable=False)
        )
        batch_op.add_column(
            sa.Column("source", sa.String(length=40), server_default="manual_search", nullable=False)
        )
        batch_op.add_column(
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column(
                "updated_at",
                sa.DateTime(timezone=True),
                server_default=sa.text("CURRENT_TIMESTAMP"),
                nullable=False,
            )
        )
        batch_op.create_check_constraint(
            "ck_food_diary_quantity_grams_pos", "quantity_grams > 0"
        )
        batch_op.create_check_constraint(
            "ck_food_diary_source",
            "source IN ('manual_search', 'ai_food_scanner', 'custom_food_entry')",
        )

    # Backfill quantity_grams for any pre-existing diary rows using food default_serving_size
    op.execute(
        """
        UPDATE food_diary
        SET quantity_grams = COALESCE(
            (SELECT f.default_serving_size * food_diary.quantity FROM foods f WHERE f.food_id = food_diary.food_id),
            100.0 * food_diary.quantity
        )
        """
    )


def downgrade() -> None:
    with op.batch_alter_table("food_diary") as batch_op:
        batch_op.drop_constraint("ck_food_diary_source", type_="check")
        batch_op.drop_constraint("ck_food_diary_quantity_grams_pos", type_="check")
        batch_op.drop_column("updated_at")
        batch_op.drop_column("created_at")
        batch_op.drop_column("source")
        batch_op.drop_column("quantity_grams")

