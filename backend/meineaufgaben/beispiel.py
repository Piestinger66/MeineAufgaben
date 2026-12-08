"""Erfundener Beispielplan für Tests und zum Ausprobieren.

    $env:MEINEAUFGABEN_DATA_DIR = "C:\\Temp\\meineaufgaben-test"
    uv run python -m meineaufgaben.beispiel

Legt nur den Plan „Beispiel: Umzug“ an, andere Pläne bleiben unberührt. Gibt es schon eine
Datenbank, wird sie vorher gesichert (Anlass „vor-beispiel“). Die Fälligkeiten richten sich
nach dem heutigen Tag, damit überfällig/heute/diese Woche immer etwas zeigen. Die Daten laufen
über die Services – dieselben Prüfungen wie in der Oberfläche.
"""

import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from meineaufgaben.config import Settings, load_settings
from meineaufgaben.db.migrate import database_revision, upgrade_to_head
from meineaufgaben.db.models import Plan, Priority, Progress
from meineaufgaben.db.session import make_engine
from meineaufgaben.errors import DomainError
from meineaufgaben.instance import AlreadyRunning, single_instance
from meineaufgaben.schemas import (
    BucketCreate,
    ChecklistCreate,
    ChecklistUpdate,
    LabelCreate,
    PlanCreate,
    TaskCreate,
    TaskUpdate,
)
from meineaufgaben.services import buckets as bucket_service
from meineaufgaben.services import checklist as checklist_service
from meineaufgaben.services import labels as label_service
from meineaufgaben.services import plans as plan_service
from meineaufgaben.services import tasks as task_service
from meineaufgaben.services.backup import create_backup

EXAMPLE_NAME = "Beispiel: Umzug"
THIS_WEEK_TITLE = "Nachsendeauftrag stellen"
BUCKETS = ("In Arbeit", "Warten auf", "Erledigt")  # „Zu erledigen“ legt create_plan an
LABELS = {"Behörde": "rot", "Einkauf": "gruen", "Handwerker": "orange", "Familie": "lila"}


@dataclass(frozen=True)
class Example:
    bucket: int  # Index in der Bucket-Reihenfolge
    title: str
    priority: Priority = Priority.MEDIUM
    progress: Progress = Progress.NOT_STARTED
    start: int | None = None  # Tage ab heute
    due: int | str | None = None  # Tage ab heute oder "week" = Ende dieser Woche
    labels: tuple[str, ...] = ()
    notes: str = ""
    checklist: tuple[tuple[str, bool], ...] = field(default=())


EXAMPLES = (
    Example(
        0,
        "Halteverbotszone beantragen",
        Priority.URGENT,
        due=-3,
        labels=("Behörde",),
        notes="Beim Ordnungsamt, mindestens zwei Wochen vor dem Umzug.",
    ),
    Example(
        0,
        "Ummeldung beim Meldeamt",
        Priority.URGENT,
        due=-1,
        labels=("Behörde",),
        notes="Personalausweis und Wohnungsgeberbestätigung mitnehmen.",
    ),
    Example(
        0,
        "Umzugskartons besorgen",
        Priority.IMPORTANT,
        due=0,
        labels=("Einkauf",),
        checklist=(
            ("20 große Kartons", True),
            ("Klebeband", True),
            ("Packpapier", False),
            ("Marker", False),
        ),
    ),
    Example(
        0,
        THIS_WEEK_TITLE,
        Priority.MEDIUM,
        due="week",
        notes="Online bei der Post, für sechs Monate.",
    ),
    Example(
        0,
        "Internetanschluss ummelden",
        Priority.LOW,
        notes="Kundennummer steht auf der letzten Rechnung.",
    ),
    Example(
        1,
        "Küche abbauen",
        Priority.IMPORTANT,
        Progress.IN_PROGRESS,
        start=-3,
        due=10,
        labels=("Handwerker",),
        notes="Elektriker für den Herd anrufen.",
    ),
    Example(
        1, "Kinderzimmer packen", Priority.MEDIUM, Progress.IN_PROGRESS, due=6, labels=("Familie",)
    ),
    Example(
        2,
        "Angebot der Umzugsfirma",
        Priority.URGENT,
        due=1,
        labels=("Handwerker",),
        notes="Drei Angebote vergleichen: Preis, Versicherung, Termin.",
    ),
    Example(2, "Kaution der alten Wohnung", Priority.LOW, due=30, labels=("Behörde",)),
    Example(2, "Rückruf Vermieter wegen Übergabe", Priority.MEDIUM),
    Example(
        3, "Neue Wohnung besichtigen", Priority.MEDIUM, Progress.COMPLETED, labels=("Familie",)
    ),
    Example(
        3, "Mietvertrag unterschreiben", Priority.IMPORTANT, Progress.COMPLETED, labels=("Behörde",)
    ),
)


def _date(today: date, offset: int | str | None) -> date | None:
    if offset is None:
        return None
    if offset == "week":
        return today + timedelta(days=6 - today.weekday())  # Sonntag dieser Woche
    return today + timedelta(days=int(offset))


def _check_not_there(session: Session) -> None:
    if session.scalar(select(Plan.id).where(Plan.name == EXAMPLE_NAME)) is not None:
        raise DomainError("example_exists", f"Den Plan „{EXAMPLE_NAME}“ gibt es schon.")


def add_example(session: Session, today: date | None = None) -> Plan:
    """Legt den Beispielplan an und liefert ihn."""
    today = today or date.today()
    _check_not_there(session)
    plan = plan_service.create_plan(session, PlanCreate(name=EXAMPLE_NAME, color="orange"))
    for name in BUCKETS:
        bucket_service.create_bucket(session, plan.id, BucketCreate(name=name))
    labels = {
        name: label_service.create_label(session, plan.id, LabelCreate(name=name, color=color))
        for name, color in LABELS.items()
    }
    buckets = plan.buckets
    # Neue Aufgaben landen oben im Bucket – rückwärts anlegen, damit die Reihenfolge der
    # Liste oben erhalten bleibt.
    for example in reversed(EXAMPLES):
        task = task_service.create_task(
            session, buckets[example.bucket].id, TaskCreate(title=example.title)
        )
        changes = TaskUpdate(
            priority=example.priority,
            progress=example.progress,
            start_date=_date(today, example.start),
            due_date=_date(today, example.due),
            notes=example.notes,
            label_ids=[labels[name].id for name in example.labels],
        )
        task_service.update_task(session, task.id, changes)
        for text, done in example.checklist:
            task = checklist_service.add_item(session, task.id, ChecklistCreate(text=text))
            if done:
                item = task.checklist_items[-1]
                checklist_service.update_item(session, item.id, ChecklistUpdate(done=True))
    session.refresh(plan)
    return plan


def _example_in_file(settings: Settings) -> bool:
    """Gibt es den Beispielplan schon? Vor der Sicherung prüfen (sonst entsteht eine unnötige)."""
    connection = sqlite3.connect(f"{settings.db_path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        row = connection.execute("SELECT 1 FROM plan WHERE name = ?", (EXAMPLE_NAME,)).fetchone()
    finally:
        connection.close()
    return row is not None


def run(settings: Settings) -> None:
    if database_revision(settings.db_path) is not None:
        if _example_in_file(settings):
            raise DomainError("example_exists", f"Den Plan „{EXAMPLE_NAME}“ gibt es schon.")
        # Sicherheitsnetz, auch für eine anstehende Migration.
        backup = create_backup(settings.db_path, settings.backup_dir, reason="vor-beispiel")
        print(f"Sicherung angelegt: {backup}")
    upgrade_to_head(settings.db_url)
    engine = make_engine(settings.db_url)
    try:
        with Session(engine) as session:
            add_example(session)
    finally:
        engine.dispose()
    print(f"Beispielplan angelegt: {EXAMPLE_NAME}")


def main() -> None:
    settings = load_settings()
    try:
        # Nicht neben dem laufenden Programm in dieselbe Datenbank schreiben.
        with single_instance(settings.data_dir):
            run(settings)
    except AlreadyRunning:
        sys.exit(
            "Meine Aufgaben läuft mit diesem Datenordner. Bitte das Programm vorher schließen."
        )
    except DomainError as exc:
        sys.exit(exc.message)


if __name__ == "__main__":
    main()
