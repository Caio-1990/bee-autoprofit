"""Estados e transições do veículo (PRD / Épico D)."""

from __future__ import annotations

from enum import StrEnum


class VehicleState(StrEnum):
    rascunho = "rascunho"
    em_preparacao = "em_preparacao"
    disponivel = "disponivel"
    vendido = "vendido"
    cancelado = "cancelado"


TERMINAL_STATES: frozenset[VehicleState] = frozenset({VehicleState.vendido, VehicleState.cancelado})

# De -> conjunto de estados permitidos
ALLOWED_TRANSITIONS: dict[VehicleState, frozenset[VehicleState]] = {
    VehicleState.rascunho: frozenset({VehicleState.em_preparacao, VehicleState.disponivel, VehicleState.cancelado}),
    VehicleState.em_preparacao: frozenset({VehicleState.disponivel, VehicleState.cancelado}),
    VehicleState.disponivel: frozenset({VehicleState.em_preparacao, VehicleState.vendido, VehicleState.cancelado}),
    VehicleState.vendido: frozenset(),
    VehicleState.cancelado: frozenset(),
}


def is_transition_allowed(from_state: str, to_state: str) -> bool:
    try:
        f = VehicleState(from_state)
        t = VehicleState(to_state)
    except ValueError:
        return False
    if f in TERMINAL_STATES:
        return False
    allowed = ALLOWED_TRANSITIONS.get(f)
    return allowed is not None and t in allowed


def requires_preparation_reason(to_state: str) -> bool:
    """Motivo obrigatório ao entrar em preparação (inclui reabertura desde disponivel)."""
    try:
        return VehicleState(to_state) == VehicleState.em_preparacao
    except ValueError:
        return False
