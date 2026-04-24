"""Regras mínimas de lançamentos financeiros (Épico E, sem BD)."""

from datetime import date

import pytest

from bee_autoprofit.domain.finance import (
    FinancialEntryStatus,
    FinancialEntryType,
    cash_status_settled,
    compute_situacao_pagamento,
    status_allowed_for_type,
    validate_financial_entry_rules,
)


@pytest.mark.parametrize(
    ("tipo", "status", "ok"),
    [
        ("receita", "pendente", True),
        ("receita", "recebido", True),
        ("receita", "pago", False),
        ("despesa", "pendente", True),
        ("despesa", "pago", True),
        ("despesa", "recebido", False),
    ],
)
def test_status_allowed_for_type(tipo: str, status: str, ok: bool) -> None:
    assert status_allowed_for_type(tipo, status) is ok


def test_quitado_exige_data_pagamento() -> None:
    with pytest.raises(ValueError, match="data de pagamento"):
        validate_financial_entry_rules(
            tipo=FinancialEntryType.receita.value,
            status=FinancialEntryStatus.recebido.value,
            data_pagamento=None,
        )


def test_pendente_sem_data_pagamento() -> None:
    validate_financial_entry_rules(
        tipo=FinancialEntryType.despesa.value,
        status=FinancialEntryStatus.pendente.value,
        data_pagamento=None,
    )


def test_pendente_com_data_pagamento_rejeita() -> None:
    with pytest.raises(ValueError, match="pendentes"):
        validate_financial_entry_rules(
            tipo=FinancialEntryType.receita.value,
            status=FinancialEntryStatus.pendente.value,
            data_pagamento=date(2026, 1, 1),
        )


def test_cash_status_settled() -> None:
    assert cash_status_settled(FinancialEntryStatus.pago.value) is True
    assert cash_status_settled(FinancialEntryStatus.pendente.value) is False


def test_compute_situacao_quitado() -> None:
    today = date(2026, 6, 15)
    assert (
        compute_situacao_pagamento(
            tipo=FinancialEntryType.despesa.value,
            status=FinancialEntryStatus.pago.value,
            data_competencia=date(2026, 5, 1),
            today=today,
        )
        == "quitado"
    )


def test_compute_situacao_atrasado() -> None:
    today = date(2026, 6, 15)
    assert (
        compute_situacao_pagamento(
            tipo=FinancialEntryType.despesa.value,
            status=FinancialEntryStatus.pendente.value,
            data_competencia=date(2026, 5, 1),
            today=today,
        )
        == "atrasado"
    )


def test_compute_situacao_em_aberto() -> None:
    today = date(2026, 6, 15)
    assert (
        compute_situacao_pagamento(
            tipo=FinancialEntryType.despesa.value,
            status=FinancialEntryStatus.pendente.value,
            data_competencia=date(2026, 7, 1),
            today=today,
        )
        == "em_aberto"
    )
