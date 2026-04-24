"""Validação do corpo de criação de lançamentos (parcelas / plano)."""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from bee_autoprofit.api.schemas.finance import FinancialEntryCreate
from bee_autoprofit.domain.finance import (
    FinancialEntryStatus,
    FinancialEntryType,
    FinancialSeriesKind,
)


def test_parcelado_primeira_quitada_com_data() -> None:
    m = FinancialEntryCreate(
        data_competencia=date(2026, 4, 21),
        data_pagamento=date(2026, 4, 21),
        amount=Decimal("1000"),
        tipo=FinancialEntryType.despesa,
        status=FinancialEntryStatus.pago,
        schedule_mode=FinancialSeriesKind.parcelado,
        installment_total=8,
    )
    assert m.installment_total == 8


def test_parcelado_primeira_pendente_sem_data() -> None:
    m = FinancialEntryCreate(
        data_competencia=date(2026, 4, 21),
        data_pagamento=None,
        amount=Decimal("1000"),
        tipo=FinancialEntryType.despesa,
        status=FinancialEntryStatus.pendente,
        schedule_mode=FinancialSeriesKind.parcelado,
        installment_total=3,
    )
    assert m.data_pagamento is None


def test_parcelado_primeira_pendente_com_data_rejeita() -> None:
    with pytest.raises(ValidationError):
        FinancialEntryCreate(
            data_competencia=date(2026, 4, 21),
            data_pagamento=date(2026, 4, 21),
            amount=Decimal("1000"),
            tipo=FinancialEntryType.despesa,
            status=FinancialEntryStatus.pendente,
            schedule_mode=FinancialSeriesKind.parcelado,
            installment_total=3,
        )


def test_recorrente_plano_mesmo_que_parcelado() -> None:
    FinancialEntryCreate(
        data_competencia=date(2026, 4, 1),
        data_pagamento=date(2026, 4, 1),
        amount=Decimal("500"),
        tipo=FinancialEntryType.despesa,
        status=FinancialEntryStatus.pago,
        schedule_mode=FinancialSeriesKind.recorrente,
        installment_total=12,
    )


def test_pontual_com_installment_total_rejeita() -> None:
    with pytest.raises(ValidationError):
        FinancialEntryCreate(
            data_competencia=date(2026, 4, 1),
            amount=Decimal("10"),
            tipo=FinancialEntryType.despesa,
            status=FinancialEntryStatus.pendente,
            schedule_mode=FinancialSeriesKind.pontual,
            installment_total=2,
        )
