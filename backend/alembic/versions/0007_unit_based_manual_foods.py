"""Add unit-based serving metadata to foods and unit quantity snapshots to food_diary.

Revision ID: 0007_unit_based_manual_foods
Revises: 0006_phase10_food_diary
Create Date: 2026-12-11 19:45:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0007_unit_based_manual_foods"
down_revision: Union[str, Sequence[str], None] = "0006_phase10_food_diary"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("foods") as batch_op:
        batch_op.add_column(
            sa.Column("serving_unit", sa.String(length=30), server_default="grams", nullable=False)
        )
        batch_op.add_column(
            sa.Column("unit_type", sa.String(length=20), server_default="weight", nullable=False)
        )
        batch_op.add_column(
            sa.Column("reference_quantity", sa.Float(), server_default="100.0", nullable=False)
        )
        batch_op.create_check_constraint(
            "ck_food_unit_type",
            "unit_type IN ('count', 'weight', 'volume')",
        )
        batch_op.create_check_constraint(
            "ck_food_ref_qty_pos",
            "reference_quantity > 0",
        )

    with op.batch_alter_table("food_diary") as batch_op:
        batch_op.add_column(sa.Column("unit_quantity", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("unit_name", sa.String(length=30), nullable=True))

    op.execute(
        """
        UPDATE food_diary
        SET unit_quantity = quantity_grams,
            unit_name = 'grams'
        WHERE unit_quantity IS NULL
        """
    )


def downgrade() -> None:
    with op.batch_alter_table("food_diary") as batch_op:
        batch_op.drop_column("unit_name")
        batch_op.drop_column("unit_quantity")

    with op.batch_alter_table("foods") as batch_op:
        batch_op.drop_constraint("ck_food_ref_qty_pos", type_="check")
        batch_op.drop_constraint("ck_food_unit_type", type_="check")
        batch_op.drop_column("reference_quantity")
        batch_op.drop_column("unit_type")
        batch_op.drop_column("serving_unit")
