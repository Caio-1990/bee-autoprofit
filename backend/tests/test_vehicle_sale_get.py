"""GET /vehicles/{id}/sale — `SaleOut` e serviço (H3)."""

from datetime import date, datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from bee_autoprofit.api.schemas.sales_h import SaleOut


def test_sale_out_model_validate() -> None:
    s = SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        vehicle_id=uuid4(),
        sale_competence_date=date(2026, 3, 1),
        total_amount=Decimal("30000.00"),
        seller_user_id=None,
        notes=None,
        created_by_user_id=uuid4(),
        created_at=datetime.now(tz=timezone.utc),
    )
    o = SaleOut.model_validate(s, from_attributes=True)
    assert o.total_amount == Decimal("30000.00")
