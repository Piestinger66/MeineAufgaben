"""Datenmodell (docs/design.md, Abschnitt „Datenmodell“).

Löschregeln liegen in der Datenbank (ON DELETE CASCADE) UND im ORM (passive_deletes): So
löscht auch ein direktes SQL-DELETE alle abhängigen Zeilen, und das ORM lädt sie vorher
nicht unnötig.
"""

import uuid
from datetime import UTC, date, datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from meineaufgaben.domain.links import TARGET_MAX
from meineaufgaben.domain.recurrence import RecurUnit, mask_to_days

# Feste Namen für Constraints – nötig, damit Alembic sie bei späteren Tabellen-Umbauten
# (SQLite „batch“) wiederfindet.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

TITLE_MAX = 255
NAME_MAX = 100
LABEL_NAME_MAX = 50
COLOR_MAX = 20
NOTES_MAX = 10_000  # Notizen sind Text; die Grenze prüft schemas.py


def utcnow() -> datetime:
    """UTC ohne Zeitzonen-Angabe: SQLite speichert keine Zeitzone, so bleibt es eindeutig."""
    return datetime.now(UTC).replace(tzinfo=None)


def new_uid() -> str:
    return str(uuid.uuid4())


class Progress(StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class Priority(StrEnum):
    URGENT = "urgent"
    IMPORTANT = "important"
    MEDIUM = "medium"
    LOW = "low"


def _enum(enum_class: type[StrEnum], name: str) -> Enum:
    """Als Text mit CHECK-Constraint speichern (Werte, nicht Python-Namen)."""
    return Enum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda members: [member.value for member in members],
        validate_strings=True,
    )


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class AppSetting(Base):
    """Einstellungen als Schlüssel/JSON-Wert (Hell/Dunkel, Filter je Plan …). Serverseitig,
    weil localStorage bei zufälligem Port nach jedem Start leer wäre."""

    __tablename__ = "app_setting"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[str] = mapped_column(Text)


class Plan(Base):
    __tablename__ = "plan"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX))
    color: Mapped[str] = mapped_column(String(COLOR_MAX))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    archived: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    buckets: Mapped[list["Bucket"]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Bucket.sort_order",
    )
    labels: Mapped[list["Label"]] = relationship(
        back_populates="plan",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Label.id",
    )


class Bucket(Base):
    __tablename__ = "bucket"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plan.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    plan: Mapped[Plan] = relationship(back_populates="buckets")
    tasks: Mapped[list["Task"]] = relationship(
        back_populates="bucket",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="Task.sort_order",
    )


class Label(Base):
    __tablename__ = "label"

    id: Mapped[int] = mapped_column(primary_key=True)
    plan_id: Mapped[int] = mapped_column(ForeignKey("plan.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(LABEL_NAME_MAX))
    color: Mapped[str] = mapped_column(String(COLOR_MAX))

    plan: Mapped[Plan] = relationship(back_populates="labels")


task_label = Table(
    "task_label",
    Base.metadata,
    Column("task_id", ForeignKey("task.id", ondelete="CASCADE"), primary_key=True),
    Column("label_id", ForeignKey("label.id", ondelete="CASCADE"), primary_key=True),
)


class Task(Base):
    __tablename__ = "task"
    __table_args__ = (
        Index("ix_task_bucket_order", "bucket_id", "sort_order"),
        # Grenzen der Wiederholung auch in der Datenbank: Zeilen aus fremden Sicherungen landen
        # beim Wiederherstellen in einer frisch migrierten Datenbank und scheitern hier.
        CheckConstraint(
            "recur_interval IS NULL OR recur_interval BETWEEN 1 AND 99", name="recur_interval"
        ),
        CheckConstraint(
            "recur_weekdays IS NULL OR recur_weekdays BETWEEN 1 AND 127", name="recur_weekdays"
        ),
        CheckConstraint(
            "recur_month_day IS NULL OR recur_month_day BETWEEN 1 AND 31", name="recur_month_day"
        ),
        CheckConstraint("(recur_unit IS NULL) = (recur_interval IS NULL)", name="recur_complete"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Stabile, weltweit eindeutige ID – für den späteren ICS-Austausch mit dem Kalender.
    uid: Mapped[str] = mapped_column(String(36), unique=True, default=new_uid)
    # plan_id doppelt zu bucket.plan_id: schnelle plan-übergreifende Abfragen. Die Services
    # halten beide stimmig (Aufgabe wandert nur zwischen Buckets desselben Plans).
    plan_id: Mapped[int] = mapped_column(ForeignKey("plan.id", ondelete="CASCADE"), index=True)
    bucket_id: Mapped[int] = mapped_column(ForeignKey("bucket.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(TITLE_MAX))
    notes: Mapped[str] = mapped_column(Text, default="")
    progress: Mapped[Progress] = mapped_column(
        _enum(Progress, "progress"), default=Progress.NOT_STARTED
    )
    priority: Mapped[Priority] = mapped_column(_enum(Priority, "priority"), default=Priority.MEDIUM)
    start_date: Mapped[date | None] = mapped_column(Date)
    due_date: Mapped[date | None] = mapped_column(Date, index=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)
    # Wiederholung (Plan 8): Regel der offenen Aufgabe; beim Abhaken in die Nachfolgerin kopiert.
    recur_unit: Mapped[RecurUnit | None] = mapped_column(_enum(RecurUnit, "recur_unit"))
    recur_interval: Mapped[int | None] = mapped_column(Integer)
    recur_weekdays: Mapped[int | None] = mapped_column(Integer)  # Bitmaske Mo=1 … So=64
    recur_month_day: Mapped[int | None] = mapped_column(Integer)  # gemerkter Monatstag
    recur_until: Mapped[date | None] = mapped_column(Date)
    previous_task_id: Mapped[int | None] = mapped_column(
        ForeignKey("task.id", ondelete="SET NULL"), index=True
    )
    # Automatisch angelegte Nachfolgerin, seither unverändert → darf beim Zurücknehmen weg.
    untouched: Mapped[bool] = mapped_column(default=False, server_default=text("0"))

    bucket: Mapped[Bucket] = relationship(back_populates="tasks")
    labels: Mapped[list[Label]] = relationship(secondary=task_label, passive_deletes=True)
    checklist_items: Mapped[list["ChecklistItem"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ChecklistItem.sort_order",
    )
    links: Mapped[list["TaskLink"]] = relationship(
        back_populates="task",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="TaskLink.sort_order",
    )

    @property
    def label_ids(self) -> list[int]:
        """Für die API: Bezeichnungen nur als IDs, sortiert."""
        return sorted(label.id for label in self.labels)

    @property
    def recurrence(self) -> dict | None:
        """Für die API: Regel als ein Block (Wochentage als Liste), None ohne Wiederholung."""
        if self.recur_unit is None:
            return None
        return {
            "unit": self.recur_unit,
            "interval": self.recur_interval,
            "weekdays": None if self.recur_weekdays is None else mask_to_days(self.recur_weekdays),
            "until": self.recur_until,
            "month_day": self.recur_month_day,
        }


class ChecklistItem(Base):
    __tablename__ = "checklist_item"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), index=True)
    text: Mapped[str] = mapped_column(String(TITLE_MAX))
    done: Mapped[bool] = mapped_column(default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    task: Mapped[Task] = relationship(back_populates="checklist_items")


class TaskLink(Base):
    """Verweis auf Webseite, OneNote-Notiz, Datei oder Ordner (Plan 9). target ist beim
    Speichern geprüft, wird aber vor jedem Öffnen erneut geprüft (services/links.py)."""

    __tablename__ = "task_link"

    id: Mapped[int] = mapped_column(primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("task.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(TITLE_MAX), default="")  # leer = aus dem Ziel
    target: Mapped[str] = mapped_column(String(TARGET_MAX))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    task: Mapped[Task] = relationship(back_populates="links")
