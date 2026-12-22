"""Ein- und Ausgabeformate der API.

Eingaben: unbekannte Felder werden abgelehnt (extra="forbid"), Texte getrimmt und auf Länge
geprüft – mit deutschen Meldungen, weil die Oberfläche sie direkt anzeigt.
"""

from collections.abc import Callable
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from meineaufgaben.db.models import (
    LABEL_NAME_MAX,
    NAME_MAX,
    NOTES_MAX,
    TITLE_MAX,
    Priority,
    Progress,
)
from meineaufgaben.domain.colors import COLORS, DEFAULT_COLOR
from meineaufgaben.domain.limits import MAX_BUCKETS, MAX_HIDDEN_PLANS, MAX_LABELS, MAX_TASKS


def _text(max_length: int, what: str) -> Callable[[str], str]:
    def check(value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError(f"{what} darf nicht leer sein.")
        if len(value) > max_length:
            raise ValueError(f"{what} darf höchstens {max_length} Zeichen lang sein.")
        return value

    return check


def _known_color(value: str) -> str:
    if value not in COLORS:
        raise ValueError("Unbekannte Farbe.")
    return value


def _notes(value: str) -> str:
    # Notizen bleiben wie eingegeben (Zeilenumbrüche, Leerzeichen); nur die Länge zählt.
    if len(value) > NOTES_MAX:
        raise ValueError(f"Die Notizen dürfen höchstens {NOTES_MAX} Zeichen lang sein.")
    return value


def _link_name(value: str) -> str:
    value = value.strip()  # leer ist erlaubt: Die Oberfläche zeigt dann das Ziel
    if len(value) > TITLE_MAX:
        raise ValueError(f"Der Name darf höchstens {TITLE_MAX} Zeichen lang sein.")
    return value


Name = Annotated[str, AfterValidator(_text(NAME_MAX, "Der Name"))]
Title = Annotated[str, AfterValidator(_text(TITLE_MAX, "Der Titel"))]
ChecklistText = Annotated[str, AfterValidator(_text(TITLE_MAX, "Der Eintrag"))]
Notes = Annotated[str, AfterValidator(_notes)]
LinkName = Annotated[str, AfterValidator(_link_name)]
LabelName = Annotated[str, AfterValidator(_text(LABEL_NAME_MAX, "Die Bezeichnung"))]
Color = Annotated[str, AfterValidator(_known_color)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Eingaben ----------------------------------------------------------------------------


class PlanCreate(Input):
    name: Name
    color: Color = DEFAULT_COLOR


class PlanUpdate(Input):
    """Nur gesetzte Felder werden geändert (None = unverändert)."""

    name: Name | None = None
    color: Color | None = None
    archived: bool | None = None


class BucketCreate(Input):
    name: Name


class BucketUpdate(Input):
    name: Name


class BucketOrder(Input):
    ids: list[int] = Field(max_length=MAX_BUCKETS)


class LabelCreate(Input):
    name: LabelName
    color: Color


class LabelUpdate(Input):
    name: LabelName | None = None
    color: Color | None = None


class CurrentPlan(Input):
    plan_id: int | None


ViewMode = Literal["plan", "my_tasks", "calendar"]


class CurrentView(Input):
    """Zuletzt offene Ansicht: ein Plan, „Übersicht“ oder „Kalender“."""

    view: ViewMode


def _unique(values: list) -> list:
    """Doppelte Einträge entfernen, Reihenfolge behalten."""
    return list(dict.fromkeys(values))


Theme = Literal["system", "light", "dark"]
DueFilter = Literal["overdue", "today", "this_week", "no_date"]
SortColumn = Literal["bucket", "title", "progress", "priority", "start_date", "due_date"]


class ThemeSetting(Input):
    theme: Theme


class TaskFilter(Input):
    due: Annotated[list[DueFilter], AfterValidator(_unique)] = Field(
        default_factory=list, max_length=4
    )
    priority: Annotated[list[Priority], AfterValidator(_unique)] = Field(
        default_factory=list, max_length=4
    )
    progress: Annotated[list[Progress], AfterValidator(_unique)] = Field(
        default_factory=list, max_length=3
    )
    label_ids: Annotated[list[int], AfterValidator(_unique)] = Field(
        default_factory=list, max_length=MAX_LABELS
    )


class TaskSort(Input):
    column: SortColumn = "bucket"
    direction: Literal["asc", "desc"] = "asc"


class PlanView(Input):
    """Ansicht eines Plans, wie sie sich das Programm merkt (ohne Suchtext)."""

    view: Literal["board", "list"] = "board"
    sort: TaskSort = Field(default_factory=TaskSort)
    filter: TaskFilter = Field(default_factory=TaskFilter)


class CalendarView(Input):
    """Kalender, wie ihn sich das Programm merkt (ohne Zeitraum und Suchtext)."""

    mode: Literal["month", "week"] = "month"
    hidden_plan_ids: Annotated[list[int], AfterValidator(_unique)] = Field(
        default_factory=list, max_length=MAX_HIDDEN_PLANS
    )
    # beim Export abgewählt (Plan 14); fehlt in Werten aus älteren Fassungen
    export_excluded_plan_ids: Annotated[list[int], AfterValidator(_unique)] = Field(
        default_factory=list, max_length=MAX_HIDDEN_PLANS
    )


ReminderTime = Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]


class ReminderSetting(Input):
    """Tägliche Erinnerung: an/aus und Uhrzeit (Ortszeit, HH:MM)."""

    enabled: bool = True
    time: ReminderTime = "08:00"


class PrintOptions(Input):
    """Häkchen im Druckdialog (Plan 15)."""

    details: bool = False  # Notizen und Checklisten
    completed: bool = False  # erledigte Aufgaben


class AutostartSetting(Input):
    enabled: bool


class AutostartState(BaseModel):
    """available: false im Browserbetrieb oder wenn uvw.exe fehlt – dann kein Schalter."""

    available: bool
    enabled: bool


class TaskCreate(Input):
    title: Title


class QuickTaskCreate(Input):
    """Schnellerfassung in Übersicht und Kalender: Plan statt Bucket, Fälligkeit optional."""

    title: Title
    due_date: date | None = None


RecurUnitName = Literal["day", "week", "month", "year"]
Weekday = Annotated[int, Field(ge=0, le=6)]


class Recurrence(Input):
    """Wiederholung einer Aufgabe. weekdays: 0 = Mo … 6 = So, nur bei Wochen;
    None = Wochentag der Fälligkeit."""

    unit: RecurUnitName
    interval: int = Field(default=1, ge=1, le=99)
    weekdays: list[Weekday] | None = Field(default=None, max_length=7)
    until: date | None = None

    @model_validator(mode="after")
    def _weekdays_fit(self) -> "Recurrence":
        if self.weekdays is None:
            return self
        if self.unit != "week":
            raise ValueError("Wochentage gibt es nur bei wöchentlicher Wiederholung.")
        if not self.weekdays:
            raise ValueError("Bitte mindestens einen Wochentag wählen.")
        if len(set(self.weekdays)) != len(self.weekdays):
            raise ValueError("Jeder Wochentag darf nur einmal vorkommen.")
        return self


class TaskUpdate(Input):
    """Nur mitgeschickte Felder werden geändert. Die Datumsfelder dürfen null sein (= leeren),
    alle anderen nicht."""

    title: Title | None = None
    notes: Notes | None = None
    progress: Progress | None = None
    priority: Priority | None = None
    start_date: date | None = None
    due_date: date | None = None
    label_ids: list[int] | None = Field(default=None, max_length=MAX_LABELS)
    # null = Wiederholung entfernen; fehlt das Feld, bleibt sie unverändert.
    recurrence: Recurrence | None = None

    @model_validator(mode="after")
    def _required_fields_not_null(self) -> "TaskUpdate":
        for field in ("title", "notes", "progress", "priority", "label_ids"):
            if field in self.model_fields_set and getattr(self, field) is None:
                raise ValueError(f"Das Feld „{field}“ darf nicht leer sein.")
        return self


class TaskOrder(Input):
    ids: list[int] = Field(max_length=MAX_TASKS)


RowId = Annotated[int, Field(ge=1, le=2**63 - 1)]  # mehr kann SQLite nicht speichern


class TaskTarget(Input):
    """Ziel beim Verschieben und Kopieren; ohne Bucket gilt der erste (notfalls ein neuer)."""

    plan_id: RowId
    bucket_id: RowId | None = None


class ChecklistCreate(Input):
    text: ChecklistText


class ChecklistUpdate(Input):
    text: ChecklistText | None = None
    done: bool | None = None


class LinkCreate(Input):
    """target prüft der Dienst (services/links.py) – beim Speichern und beim Öffnen gleich."""

    target: str
    name: LinkName = ""


class LinkUpdate(Input):
    target: str | None = None
    name: LinkName | None = None


# --- Ausgaben ----------------------------------------------------------------------------


class BucketOut(Output):
    id: int
    name: str
    sort_order: int


class LabelOut(Output):
    id: int
    name: str
    color: str


class PlanSummary(Output):
    id: int
    name: str
    color: str
    archived: bool


class PlanDetail(PlanSummary):
    buckets: list[BucketOut]
    labels: list[LabelOut]


class QuickAddPlan(Output):
    """Vorauswahl der Schnellerfassung, schon aufgelöst; None = kein aktiver Plan."""

    plan_id: int | None


class ChecklistItemOut(Output):
    id: int
    text: str
    done: bool


class LinkOut(Output):
    id: int
    name: str
    target: str


class RecurrenceOut(Output):
    unit: RecurUnitName
    interval: int
    weekdays: list[int] | None
    until: date | None
    month_day: int | None  # gemerkter Monatstag (nur Ausgabe)


class TaskOut(Output):
    id: int
    uid: str
    plan_id: int
    bucket_id: int
    title: str
    notes: str
    progress: Progress
    priority: Priority
    start_date: date | None
    due_date: date | None
    sort_order: int
    completed_at: datetime | None
    label_ids: list[int]
    checklist_items: list[ChecklistItemOut]
    links: list[LinkOut]
    recurrence: RecurrenceOut | None


class TaskUpdateOut(TaskOut):
    """Antwort auf PATCH: die Aufgabe und was die Wiederholung dabei ausgelöst hat."""

    next_task: TaskOut | None = None
    removed_task_id: int | None = None
    series_ended: bool = False
    next_task_skipped: bool = False


# --- Sicherungen -------------------------------------------------------------------------


class BackupOut(Output):
    name: str
    created: datetime
    reason: str | None  # None = von Hand
    size: int  # Bytes
    tasks: int | None  # None = Sicherung unlesbar/beschädigt


class BackupList(BaseModel):
    folder: str  # Sicherungsordner – zum Anzeigen (z. B. zum Kopieren auf einen USB-Stick)
    backups: list[BackupOut]


class RestoreResult(BaseModel):
    safety_backup: str  # Name der Sicherung mit dem Stand vor dem Wiederherstellen
