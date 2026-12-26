"""add transaction categories

Revision ID: 069b459327ff
Revises:
Create Date: 2026-12-26 19:43:33.739028
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "069b459327ff"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("transactions") as batch_op:
        batch_op.add_column(sa.Column("category_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_transactions_category_id_categories",
            "categories",
            ["category_id"],
            ["id"],
            ondelete="RESTRICT",
        )


def downgrade() -> None:
    with op.batch_alter_table("transactions") as batch_op:
        batch_op.drop_constraint(
            "fk_transactions_category_id_categories",
            type_="foreignkey",
        )
        batch_op.drop_column("category_id")
