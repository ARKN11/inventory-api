"""add security models

Revision ID: 4db7c3769d81
Revises: 9d6c9cd02ea8
Create Date: 2026-12-22 12:55:38.521310

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "4db7c3769d81"
down_revision: str | Sequence[str] | None = "9d6c9cd02ea8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""

    op.create_table(
        "permissions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        schema="inventory",
    )

    op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
        schema="inventory",
    )

    op.create_table(
        "role_permissions",
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.Column("permission_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["permission_id"],
            ["inventory.permissions.id"],
        ),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["inventory.roles.id"],
        ),
        sa.PrimaryKeyConstraint("role_id", "permission_id"),
        schema="inventory",
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["inventory.roles.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        schema="inventory",
    )

    op.create_table(
        "refresh_tokens",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("replaced_by_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["replaced_by_id"],
            ["inventory.refresh_tokens.id"],
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["inventory.users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
        schema="inventory",
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_table("refresh_tokens", schema="inventory")
    op.drop_table("users", schema="inventory")
    op.drop_table("role_permissions", schema="inventory")
    op.drop_table("roles", schema="inventory")
    op.drop_table("permissions", schema="inventory")
