"""Transições de estado (domínio, sem BD)."""

import pytest

from bee_autoprofit.domain.vehicle_state import VehicleState, is_transition_allowed, requires_preparation_reason


@pytest.mark.parametrize(
    ("from_s", "to_s", "ok"),
    [
        ("rascunho", "em_preparacao", True),
        ("rascunho", "disponivel", True),
        ("rascunho", "cancelado", True),
        ("rascunho", "vendido", False),
        ("em_preparacao", "disponivel", True),
        ("em_preparacao", "cancelado", True),
        ("disponivel", "em_preparacao", True),
        ("disponivel", "vendido", True),
        ("disponivel", "cancelado", True),
        ("vendido", "cancelado", False),
        ("cancelado", "rascunho", False),
    ],
)
def test_is_transition_allowed(from_s: str, to_s: str, ok: bool) -> None:
    assert is_transition_allowed(from_s, to_s) is ok


def test_requires_preparation_reason() -> None:
    assert requires_preparation_reason(VehicleState.em_preparacao.value) is True
    assert requires_preparation_reason(VehicleState.disponivel.value) is False
