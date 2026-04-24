"""Épico K1 — schema do dashboard."""

from datetime import date
from decimal import Decimal

from bee_autoprofit.api.schemas.dashboard import DashboardOverviewOut
from bee_autoprofit.api.schemas.finance import FinanceReportSummaryOut
from bee_autoprofit.api.schemas.sales_h import SalesMetricsOut
from bee_autoprofit.api.schemas.vehicles import TenantVehicleKpiOut
from bee_autoprofit.domain.finance import FinanceReportMode


def test_dashboard_overview_schema_roundtrip() -> None:
    d = DashboardOverviewOut(
        finance_report=FinanceReportSummaryOut(
            mode=FinanceReportMode.competencia,
            mode_label="Competência",
            date_from=date(2026, 1, 1),
            date_to=date(2026, 1, 31),
            total_receitas=Decimal("100"),
            total_despesas=Decimal("40"),
            saldo=Decimal("60"),
            lançamentos_considerados=5,
        ),
        vehicle_kpis=TenantVehicleKpiOut(
            vehicles_considered=2,
            sold_count=1,
            cancelled_count=0,
            in_pipeline_with_stock=1,
            avg_seconds_total_operational_sold=3600.0,
            avg_seconds_in_preparation_sold=1800.0,
            avg_seconds_disponivel_sold=900.0,
            vehicles_com_referencia_fipe=0,
            vehicles_com_codigo_fipe=0,
        ),
        sales_calendar=SalesMetricsOut(
            calendar_year=2026,
            calendar_month=1,
            sales_count=1,
            total_sales_amount=Decimal("50000"),
            total_commission_in_month=Decimal("500"),
            goal_monthly_revenue=None,
            goal_monthly_profit=None,
        ),
    )
    raw = d.model_dump(mode="json")
    d2 = DashboardOverviewOut.model_validate(raw)
    assert d2.finance_report.mode == FinanceReportMode.competencia
    assert d2.vehicle_kpis.sold_count == 1
