"""Regras de categoria CMV no veículo (Épico F, sem BD)."""

import uuid

import pytest

from bee_autoprofit.domain.finance import FinancialEntryType
from bee_autoprofit.domain.vehicle_costs import validate_vehicle_cost_category_binding


def test_despesa_veiculo_exige_categoria() -> None:
    vid = uuid.uuid4()
    with pytest.raises(ValueError, match="categoria"):
        validate_vehicle_cost_category_binding(
            tipo=FinancialEntryType.despesa.value,
            vehicle_id=vid,
            vehicle_cost_category_id=None,
            sale_id=None,
        )


def test_despesa_veiculo_com_venda_dispensa_categoria_cmv() -> None:
    vid = uuid.uuid4()
    sid = uuid.uuid4()
    validate_vehicle_cost_category_binding(
        tipo=FinancialEntryType.despesa.value,
        vehicle_id=vid,
        vehicle_cost_category_id=None,
        sale_id=sid,
    )


def test_despesa_veiculo_venda_nao_mistura_categoria_cmv() -> None:
    vid = uuid.uuid4()
    sid = uuid.uuid4()
    cid = uuid.uuid4()
    with pytest.raises(ValueError, match="Não combine"):
        validate_vehicle_cost_category_binding(
            tipo=FinancialEntryType.despesa.value,
            vehicle_id=vid,
            vehicle_cost_category_id=cid,
            sale_id=sid,
        )


def test_receita_veiculo_sem_categoria() -> None:
    vid = uuid.uuid4()
    validate_vehicle_cost_category_binding(
        tipo=FinancialEntryType.receita.value,
        vehicle_id=vid,
        vehicle_cost_category_id=None,
        sale_id=None,
    )


def test_despesa_sem_veiculo_sem_categoria() -> None:
    validate_vehicle_cost_category_binding(
        tipo=FinancialEntryType.despesa.value,
        vehicle_id=None,
        vehicle_cost_category_id=None,
        sale_id=None,
    )


def test_categoria_sem_veiculo_rejeita() -> None:
    cid = uuid.uuid4()
    with pytest.raises(ValueError, match="só se aplica"):
        validate_vehicle_cost_category_binding(
            tipo=FinancialEntryType.despesa.value,
            vehicle_id=None,
            vehicle_cost_category_id=cid,
            sale_id=None,
        )


def test_vehicle_cost_slug_validation() -> None:
    from bee_autoprofit.application.vehicle_cost_service import assert_valid_slug

    assert assert_valid_slug("  Pecas_1 ") == "pecas_1"
    with pytest.raises(ValueError):
        assert_valid_slug("Inválido!")
