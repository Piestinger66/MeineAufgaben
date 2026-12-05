"""Eingaben werden geprüft und mit deutschen Meldungen abgelehnt."""

import pytest
from pydantic import ValidationError

from meineaufgaben.schemas import LabelCreate, PlanCreate, PlanUpdate


def message(error: ValidationError) -> str:
    return error.errors()[0]["msg"]


def test_name_is_trimmed():
    assert PlanCreate(name="  Haushalt  ").name == "Haushalt"


def test_default_color():
    assert PlanCreate(name="Haushalt").color == "blau"


@pytest.mark.parametrize("name", ["", "   "])
def test_empty_name_is_rejected(name):
    with pytest.raises(ValidationError) as info:
        PlanCreate(name=name)
    assert "darf nicht leer sein" in message(info.value)


def test_long_name_is_rejected():
    with pytest.raises(ValidationError) as info:
        PlanCreate(name="x" * 101)
    assert "höchstens 100 Zeichen" in message(info.value)


def test_unknown_color_is_rejected():
    with pytest.raises(ValidationError) as info:
        PlanCreate(name="Haushalt", color="#ff0000")
    assert "Unbekannte Farbe" in message(info.value)


def test_unknown_fields_are_rejected():
    with pytest.raises(ValidationError):
        PlanCreate(name="Haushalt", sort_order=5)


def test_update_without_fields_changes_nothing():
    assert PlanUpdate().model_dump(exclude_none=True) == {}


def test_label_name_limit():
    with pytest.raises(ValidationError) as info:
        LabelCreate(name="x" * 51, color="rot")
    assert "höchstens 50 Zeichen" in message(info.value)
