from types import SimpleNamespace

from bee_autoprofit.application.finance_service import entry_can_delete


def test_can_delete_pending_entry() -> None:
    row = SimpleNamespace(status="pendente")
    assert entry_can_delete(row) is True


def test_cannot_delete_paid_or_received_entry() -> None:
    paid = SimpleNamespace(status="pago")
    received = SimpleNamespace(status="recebido")
    assert entry_can_delete(paid) is False
    assert entry_can_delete(received) is False
