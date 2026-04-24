"""Tipos e regras mínimas de lançamentos financeiros (Épico E)."""

from __future__ import annotations

from datetime import date
from enum import StrEnum


class FinancialEntryType(StrEnum):
    receita = "receita"
    despesa = "despesa"


class FinancialEntryStatus(StrEnum):
    pendente = "pendente"
    pago = "pago"
    recebido = "recebido"


class FinanceReportMode(StrEnum):
    caixa = "caixa"
    competencia = "competencia"


class FinancialSeriesKind(StrEnum):
    """Classificação de série.

    - pontual: um único lançamento.
    - parcelado: plano em N competências (ex.: compra em X vezes).
    - recorrente: conta mensal (um lançamento) ou plano em N meses (contrato), via `installment_total`.
    """

    pontual = "pontual"
    parcelado = "parcelado"
    recorrente = "recorrente"


def compute_situacao_pagamento(
    *,
    tipo: str,
    status: str,
    data_competencia: date,
    today: date,
) -> str:
    """Rótulo operacional: quitado | em_aberto | atrasado (pendente vencido)."""
    if cash_status_settled(status):
        return "quitado"
    if status == FinancialEntryStatus.pendente.value and data_competencia < today:
        return "atrasado"
    if status == FinancialEntryStatus.pendente.value:
        return "em_aberto"
    return "em_aberto"


def status_allowed_for_type(tipo: str, status: str) -> bool:
    if tipo == FinancialEntryType.receita.value:
        return status in (FinancialEntryStatus.pendente.value, FinancialEntryStatus.recebido.value)
    if tipo == FinancialEntryType.despesa.value:
        return status in (FinancialEntryStatus.pendente.value, FinancialEntryStatus.pago.value)
    return False


def cash_status_settled(status: str) -> bool:
    return status in (FinancialEntryStatus.pago.value, FinancialEntryStatus.recebido.value)


def validate_financial_entry_rules(
    *,
    tipo: str,
    status: str,
    data_pagamento: object | None,
) -> None:
    """Levanta ValueError com mensagem em PT se as regras mínimas falharem."""
    if not status_allowed_for_type(tipo, status):
        raise ValueError(
            "Combinação de tipo e estado inválida "
            "(receita: pendente/recebido; despesa: pendente/pago).",
        )

    if cash_status_settled(status) and data_pagamento is None:
        raise ValueError("Lançamentos quitados exigem data de pagamento.")

    if status == FinancialEntryStatus.pendente.value and data_pagamento is not None:
        raise ValueError("Lançamentos pendentes não devem ter data de pagamento.")
