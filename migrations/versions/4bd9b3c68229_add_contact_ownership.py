"""add contact ownership

Revision ID: 4bd9b3c68229
Revises: 5c86e57e11da
Create Date: 2026-07-29 20:03:12.826853

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4bd9b3c68229'
down_revision: Union[str, Sequence[str], None] = '5c86e57e11da'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "contact",
        sa.Column("user_id", sa.Integer(), nullable=False),
    )
    op.create_foreign_key(
        "fk_contact_user_id_user",
        "contact",
        "user",
        ["user_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_contact_user_id_user",
        "contact",
        type_="foreignkey",
    )
    op.drop_column("contact", "user_id")
