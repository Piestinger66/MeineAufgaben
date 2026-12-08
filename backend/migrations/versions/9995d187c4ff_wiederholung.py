"""Wiederholung

Plan 8: Spalten für wiederkehrende Aufgaben an task. Von Hand geschrieben – Autogenerate erkennt
CHECK-Constraints nicht. Vorhandene Aufgaben bekommen keine Wiederholung (alles NULL,
untouched = 0).

SQLite kann Constraints nur über einen Neuaufbau der Tabelle (batch) anlegen. Liest Alembic die
alte Tabelle dafür aus der Datenbank, ordnet es die vorhandenen Constraints bei jedem Lauf anders
an – das Schema der Live-Datenbank unterschiede sich dann von dem einer frisch migrierten, und der
Test zu Befund F2 („fremdes Schema gelangt nicht in die Live-DB“) wäre nicht mehr aussagekräftig.
Darum beschreibt TASK_V1 die Tabelle so, wie das Grundschema sie anlegt (copy_from): gleiche
Reihenfolge bei jedem Lauf.

Revision ID: 9995d187c4ff
Revises: 996f50ef1d7b
Create Date: 2026-12-08 06:26:42.572960

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from meineaufgaben.db.models import NAMING_CONVENTION


# revision identifiers, used by Alembic.
revision: str = "9995d187c4ff"
down_revision: Union[str, Sequence[str], None] = "996f50ef1d7b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _enum(name: str, *values: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, create_constraint=True, length=20)


def _task_v1() -> sa.Table:
    """Tabelle task wie nach 996f50ef1d7b_grundschema (nur für copy_from)."""
    metadata = sa.MetaData(naming_convention=NAMING_CONVENTION)
    sa.Table("plan", metadata, sa.Column("id", sa.Integer(), primary_key=True))
    sa.Table("bucket", metadata, sa.Column("id", sa.Integer(), primary_key=True))
    return sa.Table(
        "task",
        metadata,
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("uid", sa.String(length=36), nullable=False),
        sa.Column("plan_id", sa.Integer(), nullable=False),
        sa.Column("bucket_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column(
            "progress", _enum("progress", "not_started", "in_progress", "completed"), nullable=False
        ),
        sa.Column(
            "priority", _enum("priority", "urgent", "important", "medium", "low"), nullable=False
        ),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(
            ["bucket_id"], ["bucket.id"], name="fk_task_bucket_id_bucket", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["plan_id"], ["plan.id"], name="fk_task_plan_id_plan", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_task"),
        sa.UniqueConstraint("uid", name="uq_task_uid"),
        sa.Index("ix_task_bucket_order", "bucket_id", "sort_order"),
        sa.Index("ix_task_due_date", "due_date"),
        sa.Index("ix_task_plan_id", "plan_id"),
    )


CHECKS = {
    "recur_interval": "recur_interval IS NULL OR recur_interval BETWEEN 1 AND 99",
    "recur_weekdays": "recur_weekdays IS NULL OR recur_weekdays BETWEEN 1 AND 127",
    "recur_month_day": "recur_month_day IS NULL OR recur_month_day BETWEEN 1 AND 31",
    "recur_complete": "(recur_unit IS NULL) = (recur_interval IS NULL)",
}
def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("task", copy_from=_task_v1(), recreate="always") as batch_op:
        batch_op.add_column(
            sa.Column("recur_unit", _enum("recur_unit", "day", "week", "month", "year"))
        )
        batch_op.add_column(sa.Column("recur_interval", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("recur_weekdays", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("recur_month_day", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("recur_until", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("previous_task_id", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column("untouched", sa.Boolean(), server_default=sa.text("0"), nullable=False)
        )
        batch_op.create_foreign_key(
            "fk_task_previous_task_id_task",
            "task",
            ["previous_task_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_task_previous_task_id", ["previous_task_id"], unique=False)
        for name, condition in CHECKS.items():
            batch_op.create_check_constraint(name, condition)


def downgrade() -> None:
    """Downgrade schema: Tabelle nach der Beschreibung des Grundschemas neu aufbauen – die neuen
    Spalten samt Constraints und Index fallen dabei weg, die übrigen Daten bleiben."""
    with op.batch_alter_table("task", copy_from=_task_v1(), recreate="always"):
        pass
