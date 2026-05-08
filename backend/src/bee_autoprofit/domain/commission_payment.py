"""Estado de pagamento de comissão de vendedor (Épico S)."""

from __future__ import annotations

from enum import StrEnum


class CommissionPaymentStatus(StrEnum):
    pending = "pending"
    paid = "paid"
    cancelled = "cancelled"
