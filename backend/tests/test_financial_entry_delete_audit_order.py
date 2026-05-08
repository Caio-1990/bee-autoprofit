"""Garante que auditoria de exclusão é persistida antes do DELETE (FK em financial_entry_edits)."""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from bee_autoprofit.application.finance_service import delete_entry_with_audit


@pytest.mark.asyncio
async def test_delete_entry_with_audit_flushes_before_delete() -> None:
    session = MagicMock()
    order: list[str] = []

    async def flush_side_effect() -> None:
        order.append("flush")

    async def delete_side_effect(_obj: object) -> None:
        order.append("delete")

    session.flush = AsyncMock(side_effect=flush_side_effect)
    session.delete = AsyncMock(side_effect=delete_side_effect)

    user = MagicMock()
    user.id = uuid4()
    user.tenant_id = uuid4()

    entry = MagicMock()
    entry.id = uuid4()
    entry.status = "pendente"

    await delete_entry_with_audit(session, user=user, entry=entry, reason="Motivo válido")

    assert order == ["flush", "delete", "flush"]
    session.add.assert_called_once()
