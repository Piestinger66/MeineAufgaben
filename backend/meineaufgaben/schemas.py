"""Ein- und Ausgabeformate der API.

Eingaben: unbekannte Felder werden abgelehnt (extra="forbid"), Texte getrimmt und auf Länge
geprüft – mit deutschen Meldungen, weil die Oberfläche sie direkt anzeigt.
"""

from collections.abc import Callable
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from meineaufgaben.db.models import LABEL_NAME_MAX, NAME_MAX
from meineaufgaben.domain.colors import COLORS, DEFAULT_COLOR
from meineaufgaben.domain.limits import MAX_BUCKETS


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


Name = Annotated[str, AfterValidator(_text(NAME_MAX, "Der Name"))]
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
