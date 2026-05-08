from datetime import date
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db_with_tenant, require_capability
from bee_autoprofit.api.schemas.allocation import (
    ALLOCATION_RUN_DETAIL_NOTA,
    AllocationLineOut,
    AllocationRunDetailOut,
    AllocationRunRequest,
)
from bee_autoprofit.api.schemas.cash_day import (
    CashDayDetailOut,
    CashDayMovementOut,
    DailyCashSessionCloseBody,
    DailyCashSessionOpenBody,
    DailyCashSessionOut,
    daily_cash_session_to_out,
)
from bee_autoprofit.api.schemas.finance import (
    BankAccountCreate,
    BankAccountOut,
    BankAccountUpdate,
    CashRegisterCloseIn,
    CashRegisterOpenIn,
    CashRegisterOut,
    CashRegisterSummaryOut,
    FinanceReportSummaryOut,
    FinancialEntryCreate,
    FinancialEntryCreateResponse,
    FinancialEntryOut,
    FinancialEntryUpdate,
    VehicleCostCategoryCreate,
    VehicleCostCategoryOut,
    financial_entry_to_out,
)
from bee_autoprofit.api.schemas.sales_h import (
    SaleDetailOut,
    SaleLedgerLineOut,
    SaleOut,
    SalesMetricsOut,
    SaleStornoCreate,
)
from bee_autoprofit.application import (
    allocation_service,
    cash_register_service,
    cash_day_service,
    finance_service,
    sale_service,
    vehicle_cost_service,
)
from bee_autoprofit.domain.capabilities import Capability
from bee_autoprofit.domain.finance import (
    FinanceReportMode,
    FinancialEntryType,
    FinancialSeriesKind,
)
from bee_autoprofit.domain.sales import COMISSAO_PCT_LUCRO, COMISSAO_PCT_VENDA, ESTORNO_VENDA
from bee_autoprofit.infrastructure.models.allocation_run import AllocationRun
from bee_autoprofit.infrastructure.models.user import User
from bee_autoprofit.infrastructure.models.vehicle import Vehicle

router = APIRouter(prefix="/finance", tags=["finance"])


@router.get("/entries", response_model=list[FinancialEntryOut])
async def list_financial_entries(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
    competence_from: Annotated[
        date | None,
        Query(description="Filtra por data_competencia >= (competência)"),
    ] = None,
    competence_to: Annotated[
        date | None,
        Query(description="Filtra por data_competencia <= (competência)"),
    ] = None,
    vehicle_id: Annotated[UUID | None, Query()] = None,
) -> list[FinancialEntryOut]:
    rows = await finance_service.list_entries(
        session,
        user=current,
        competence_from=competence_from,
        competence_to=competence_to,
        vehicle_id=vehicle_id,
    )
    return [financial_entry_to_out(r) for r in rows]


@router.post(
    "/entries",
    response_model=FinancialEntryCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_financial_entry(
    body: FinancialEntryCreate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_WRITE.value))],
) -> FinancialEntryCreateResponse:
    try:
        if body.schedule_mode == FinancialSeriesKind.parcelado:
            rows = await finance_service.create_installment_plan(
                session,
                user=current,
                data_competencia_inicial=body.data_competencia,
                amount=body.amount,
                tipo=body.tipo.value,
                first_status=body.status.value,
                first_data_pagamento=body.data_pagamento,
                total_installments=body.installment_total,
                vehicle_id=body.vehicle_id,
                vehicle_cost_category_id=body.vehicle_cost_category_id,
                category=body.category,
                description=body.description,
                series_kind=FinancialSeriesKind.parcelado.value,
                exclude_from_shop_allocation=body.exclude_from_shop_allocation,
                cash_register_id=body.cash_register_id,
            )
            return FinancialEntryCreateResponse(
                entries=[financial_entry_to_out(r) for r in rows],
            )
        if (
            body.schedule_mode == FinancialSeriesKind.recorrente
            and body.installment_total is not None
        ):
            rows = await finance_service.create_installment_plan(
                session,
                user=current,
                data_competencia_inicial=body.data_competencia,
                amount=body.amount,
                tipo=body.tipo.value,
                first_status=body.status.value,
                first_data_pagamento=body.data_pagamento,
                total_installments=body.installment_total,
                vehicle_id=body.vehicle_id,
                vehicle_cost_category_id=body.vehicle_cost_category_id,
                category=body.category,
                description=body.description,
                series_kind=FinancialSeriesKind.recorrente.value,
                exclude_from_shop_allocation=body.exclude_from_shop_allocation,
                cash_register_id=body.cash_register_id,
            )
            return FinancialEntryCreateResponse(
                entries=[financial_entry_to_out(r) for r in rows],
            )
        row = await finance_service.create_entry(
            session,
            user=current,
            data_competencia=body.data_competencia,
            data_pagamento=body.data_pagamento,
            amount=body.amount,
            tipo=body.tipo.value,
            status=body.status.value,
            vehicle_id=body.vehicle_id,
            vehicle_cost_category_id=body.vehicle_cost_category_id,
            category=body.category,
            description=body.description,
            series_kind=body.schedule_mode.value,
            exclude_from_shop_allocation=body.exclude_from_shop_allocation,
            cash_register_id=body.cash_register_id,
        )
        return FinancialEntryCreateResponse(entries=[financial_entry_to_out(row)])
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.get("/entries/{entry_id}", response_model=FinancialEntryOut)
async def get_financial_entry(
    entry_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
) -> FinancialEntryOut:
    row = await finance_service.get_entry_for_user(session, user=current, entry_id=entry_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lançamento não encontrado.",
        )
    return financial_entry_to_out(row)


@router.patch("/entries/{entry_id}", response_model=FinancialEntryOut)
async def update_financial_entry(
    entry_id: UUID,
    body: FinancialEntryUpdate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_WRITE.value))],
) -> FinancialEntryOut:
    row = await finance_service.get_entry_for_user(session, user=current, entry_id=entry_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lançamento não encontrado.",
        )
    patch = body.model_dump(exclude_unset=True)
    try:
        updated = await finance_service.update_entry(session, user=current, entry=row, patch=patch)
        return financial_entry_to_out(updated)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.delete("/entries/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_financial_entry(
    entry_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_WRITE.value))],
) -> None:
    row = await finance_service.get_entry_for_user(session, user=current, entry_id=entry_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lançamento não encontrado.",
        )
    await finance_service.delete_entry(session, entry=row)


@router.get("/reports/summary", response_model=FinanceReportSummaryOut)
async def finance_report_summary(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
    mode: Annotated[
        FinanceReportMode,
        Query(description="caixa: filtra por data_pagamento; competencia: por data_competencia"),
    ],
    date_from: Annotated[date, Query(description="Início do intervalo (inclusivo)")],
    date_to: Annotated[date, Query(description="Fim do intervalo (inclusivo)")],
) -> FinanceReportSummaryOut:
    try:
        mode_o, d0, d1, rec, desp, saldo, n = await finance_service.report_summary(
            session,
            user=current,
            mode=mode,
            date_from=date_from,
            date_to=date_to,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    if mode_o == FinanceReportMode.caixa:
        mode_label = "Fluxo de caixa — totais filtrados por data_pagamento (movimentação efetiva)."
    else:
        mode_label = "Competência — totais filtrados por data_competencia (fato gerador económico)."
    return FinanceReportSummaryOut(
        mode=mode_o,
        mode_label=mode_label,
        date_from=d0,
        date_to=d1,
        total_receitas=rec,
        total_despesas=desp,
        saldo=saldo,
        lançamentos_considerados=n,
    )


@router.get("/cash-day/{business_date}/entries", response_model=list[FinancialEntryOut])
async def list_cash_day_entries(
    business_date: date,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
) -> list[FinancialEntryOut]:
    rows = await cash_day_service.list_entries_for_cash_day(
        session,
        user=current,
        business_date=business_date,
    )
    return [financial_entry_to_out(r) for r in rows]


@router.get("/cash-day/{business_date}", response_model=CashDayDetailOut)
async def get_cash_day_detail(
    business_date: date,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
) -> CashDayDetailOut:
    sess, mov, esperado, diff = await cash_day_service.build_cash_day_detail(
        session,
        user=current,
        business_date=business_date,
    )
    return CashDayDetailOut(
        session=daily_cash_session_to_out(sess) if sess is not None else None,
        movement=CashDayMovementOut(
            total_entradas=mov.total_entradas,
            total_saidas=mov.total_saidas,
            saldo_movimento=mov.saldo_movimento,
            num_lancamentos=mov.num_lancamentos,
        ),
        saldo_esperado_fecho=esperado,
        diferenca_conferencia=diff,
    )


@router.post(
    "/cash-day/open",
    response_model=DailyCashSessionOut,
    status_code=status.HTTP_201_CREATED,
)
async def open_cash_day_session(
    body: DailyCashSessionOpenBody,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_WRITE.value))],
) -> DailyCashSessionOut:
    try:
        row = await cash_day_service.open_session(
            session,
            user=current,
            business_date=body.business_date,
            opening_balance=body.opening_balance,
            notes_open=body.notes_open,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return daily_cash_session_to_out(row)


@router.patch("/cash-day/{session_id}/close", response_model=DailyCashSessionOut)
async def close_cash_day_session(
    session_id: UUID,
    body: DailyCashSessionCloseBody,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_WRITE.value))],
) -> DailyCashSessionOut:
    try:
        row = await cash_day_service.close_session(
            session,
            user=current,
            session_id=session_id,
            closing_balance=body.closing_balance,
            notes_close=body.notes_close,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return daily_cash_session_to_out(row)


@router.get("/cash-sessions", response_model=list[DailyCashSessionOut])
async def list_cash_sessions(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
    limit: Annotated[int, Query(ge=1, le=100, description="Máximo de sessões a devolver")] = 30,
) -> list[DailyCashSessionOut]:
    rows = await cash_day_service.list_sessions(session, user=current, limit=limit)
    return [daily_cash_session_to_out(r) for r in rows]


@router.get("/bank-accounts", response_model=list[BankAccountOut])
async def list_bank_accounts_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
    include_inactive: Annotated[bool, Query(description="Incluir contas desativadas")] = False,
) -> list[BankAccountOut]:
    rows = await cash_register_service.list_bank_accounts(
        session,
        user=current,
        include_inactive=include_inactive,
    )
    return [BankAccountOut.model_validate(r) for r in rows]


@router.get("/bank-accounts/catalog")
async def bank_accounts_catalog_route(
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
) -> list[dict[str, str | None]]:
    _ = current
    return cash_register_service.bank_catalog()


@router.post("/bank-accounts", response_model=BankAccountOut, status_code=status.HTTP_201_CREATED)
async def create_bank_account_route(
    body: BankAccountCreate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(require_capability(Capability.FINANCE_CASH_REGISTERS_MANAGE.value)),
    ],
) -> BankAccountOut:
    row = await cash_register_service.create_bank_account(
        session,
        user=current,
        bank_code=body.bank_code,
        bank_name=body.bank_name,
        branch=body.branch,
        account_number=body.account_number,
        account_type=body.account_type,
        nickname=body.nickname,
    )
    return BankAccountOut.model_validate(row)


@router.patch("/bank-accounts/{bank_account_id}", response_model=BankAccountOut)
async def update_bank_account_route(
    bank_account_id: UUID,
    body: BankAccountUpdate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(require_capability(Capability.FINANCE_CASH_REGISTERS_MANAGE.value)),
    ],
) -> BankAccountOut:
    row = await cash_register_service.get_bank_account(
        session,
        user=current,
        bank_account_id=bank_account_id,
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conta bancária não encontrada.")
    updated = await cash_register_service.update_bank_account(
        session,
        user=current,
        row=row,
        patch=body.model_dump(exclude_unset=True),
    )
    return BankAccountOut.model_validate(updated)


@router.delete("/bank-accounts/{bank_account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def deactivate_bank_account_route(
    bank_account_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(require_capability(Capability.FINANCE_CASH_REGISTERS_MANAGE.value)),
    ],
) -> None:
    row = await cash_register_service.get_bank_account(
        session,
        user=current,
        bank_account_id=bank_account_id,
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conta bancária não encontrada.")
    await cash_register_service.deactivate_bank_account(session, row=row)


@router.post("/cash-registers/open", response_model=CashRegisterOut, status_code=status.HTTP_201_CREATED)
async def open_cash_register_route(
    body: CashRegisterOpenIn,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(require_capability(Capability.FINANCE_CASH_REGISTERS_MANAGE.value)),
    ],
) -> CashRegisterOut:
    try:
        row = await cash_register_service.open_cash_register(
            session,
            user=current,
            bank_account_id=body.bank_account_id,
            opening_balance=body.opening_balance,
            notes=body.notes,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return CashRegisterOut.model_validate(row)


@router.post("/cash-registers/{cash_register_id}/close", response_model=CashRegisterOut)
async def close_cash_register_route(
    cash_register_id: UUID,
    body: CashRegisterCloseIn,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(require_capability(Capability.FINANCE_CASH_REGISTERS_MANAGE.value)),
    ],
) -> CashRegisterOut:
    row = await cash_register_service.get_cash_register(
        session,
        user=current,
        cash_register_id=cash_register_id,
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Caixa não encontrado.")
    try:
        updated = await cash_register_service.close_cash_register(
            session,
            user=current,
            row=row,
            closing_balance=body.closing_balance,
            notes=body.notes,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return CashRegisterOut.model_validate(updated)


@router.get("/cash-registers", response_model=list[CashRegisterOut])
async def list_cash_registers_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    bank_account_id: Annotated[UUID | None, Query()] = None,
) -> list[CashRegisterOut]:
    rows = await cash_register_service.list_cash_registers(
        session,
        user=current,
        status=status_filter,
        bank_account_id=bank_account_id,
    )
    return [CashRegisterOut.model_validate(r) for r in rows]


@router.get("/cash-registers/{cash_register_id}/movements", response_model=list[FinancialEntryOut])
async def list_cash_register_movements_route(
    cash_register_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
) -> list[FinancialEntryOut]:
    row = await cash_register_service.get_cash_register(
        session,
        user=current,
        cash_register_id=cash_register_id,
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Caixa não encontrado.")
    entries = await cash_register_service.list_cash_register_movements(
        session,
        user=current,
        cash_register_id=cash_register_id,
    )
    return [financial_entry_to_out(e) for e in entries]


@router.get("/cash-registers/summary", response_model=CashRegisterSummaryOut)
async def cash_register_summary_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
) -> CashRegisterSummaryOut:
    open_rows = await cash_register_service.list_cash_registers(
        session,
        user=current,
        status="aberto",
    )
    total_opening = sum((r.opening_balance for r in open_rows), Decimal("0"))
    total_calculated = sum(
        (
            (r.calculated_balance if r.calculated_balance is not None else r.opening_balance)
            for r in open_rows
        ),
        Decimal("0"),
    )
    return CashRegisterSummaryOut(
        open_registers=len(open_rows),
        total_opening_balance=total_opening,
        total_calculated_balance=total_calculated,
    )


@router.get("/vehicle-cost-categories", response_model=list[VehicleCostCategoryOut])
async def list_vehicle_cost_categories(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
    include_inactive: Annotated[
        bool,
        Query(description="Incluir categorias desativadas (gestão)"),
    ] = False,
) -> list[VehicleCostCategoryOut]:
    return await vehicle_cost_service.list_categories(
        session,
        user=current,
        include_inactive=include_inactive,
    )


@router.post(
    "/vehicle-cost-categories",
    response_model=VehicleCostCategoryOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_vehicle_cost_category(
    body: VehicleCostCategoryCreate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_WRITE.value))],
) -> VehicleCostCategoryOut:
    try:
        return await vehicle_cost_service.create_category(
            session,
            user=current,
            slug=body.slug,
            name=body.name,
            sort_order=body.sort_order,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


def _allocation_run_to_detail(
    run: AllocationRun,
    vehicle_by_id: dict[UUID, Vehicle],
) -> AllocationRunDetailOut:
    lines_out: list[AllocationLineOut] = []
    for ln in run.lines or []:
        v = vehicle_by_id.get(ln.vehicle_id)
        lines_out.append(
            AllocationLineOut(
                vehicle_id=ln.vehicle_id,
                brand=v.brand if v else None,
                model=v.model if v else None,
                plate=v.plate if v else None,
                eligible_days=ln.eligible_days,
                day_share=ln.day_share,
                allocated_amount=ln.allocated_amount,
            )
        )
    return AllocationRunDetailOut(
        id=run.id,
        tenant_id=run.tenant_id,
        calendar_year=run.calendar_year,
        calendar_month=run.calendar_month,
        total_shop_costs=run.total_shop_costs,
        total_eligible_vehicle_days=run.total_eligible_vehicle_days,
        created_at=run.created_at,
        created_by_user_id=run.created_by_user_id,
        lines=lines_out,
        nota=ALLOCATION_RUN_DETAIL_NOTA,
    )


@router.post(
    "/allocations/run",
    response_model=AllocationRunDetailOut,
    status_code=status.HTTP_201_CREATED,
)
async def run_monthly_allocation_route(
    body: AllocationRunRequest,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_WRITE.value))],
) -> AllocationRunDetailOut:
    try:
        run = await allocation_service.run_monthly_allocation(
            session,
            user=current,
            year=body.calendar_year,
            month=body.calendar_month,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    vids = [ln.vehicle_id for ln in (run.lines or [])]
    vmap: dict[UUID, Vehicle] = {}
    if vids:
        res = await session.execute(select(Vehicle).where(Vehicle.id.in_(vids)))
        vmap = {v.id: v for v in res.scalars().all()}
    return _allocation_run_to_detail(run, vmap)


@router.get(
    "/allocations/{calendar_year}/{calendar_month}",
    response_model=AllocationRunDetailOut | None,
)
async def get_monthly_allocation_route(
    calendar_year: int,
    calendar_month: int,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
) -> AllocationRunDetailOut | None:
    """`null` (200) quando ainda não existe rateio nesse mês (evita 404 ruidoso no browser)."""
    run = await allocation_service.get_run(
        session,
        user=current,
        year=calendar_year,
        month=calendar_month,
    )
    if run is None:
        return None
    vids = [ln.vehicle_id for ln in (run.lines or [])]
    vmap: dict[UUID, Vehicle] = {}
    if vids:
        res = await session.execute(select(Vehicle).where(Vehicle.id.in_(vids)))
        vmap = {v.id: v for v in res.scalars().all()}
    return _allocation_run_to_detail(run, vmap)


@router.get("/sales/metrics", response_model=SalesMetricsOut)
async def sales_metrics_route(
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
    calendar_year: Annotated[int, Query(ge=2000, le=2100)],
    calendar_month: Annotated[int, Query(ge=1, le=12)],
) -> SalesMetricsOut:
    n, total_sales, total_comm, grev, gprof = await sale_service.sales_metrics(
        session,
        user=current,
        year=calendar_year,
        month=calendar_month,
    )
    return SalesMetricsOut(
        calendar_year=calendar_year,
        calendar_month=calendar_month,
        sales_count=n,
        total_sales_amount=total_sales,
        total_commission_in_month=total_comm,
        goal_monthly_revenue=grev,
        goal_monthly_profit=gprof,
    )


@router.get("/sales/{sale_id}", response_model=SaleDetailOut)
async def get_sale_detail_route(
    sale_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
) -> SaleDetailOut:
    s = await sale_service.get_sale(session, user=current, sale_id=sale_id)
    if s is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Venda não encontrada.")
    entries = await sale_service.load_sale_financial_entries(
        session,
        tenant_id=current.tenant_id,
        sale_id=sale_id,
    )
    total_rec = Decimal("0")
    total_com = Decimal("0")
    total_est = Decimal("0")
    lines: list[SaleLedgerLineOut] = []
    for e in entries:
        lines.append(
            SaleLedgerLineOut(
                id=e.id,
                tipo=e.tipo,
                amount=e.amount,
                category=e.category,
                counterpart_entry_id=e.counterpart_entry_id,
            )
        )
        if e.tipo == FinancialEntryType.receita.value:
            total_rec += e.amount
        elif e.tipo == FinancialEntryType.despesa.value:
            if e.category == ESTORNO_VENDA:
                total_est += e.amount
            elif e.category in (COMISSAO_PCT_VENDA, COMISSAO_PCT_LUCRO):
                total_com += e.amount
    return SaleDetailOut(
        sale=SaleOut.model_validate(s),
        total_receitas=total_rec,
        total_comissoes=total_com,
        total_estornos=total_est,
        tem_estorno=total_est > 0,
        linhas=lines,
    )


@router.post(
    "/sales/{sale_id}/storno",
    response_model=FinancialEntryOut,
    status_code=status.HTTP_201_CREATED,
)
async def post_sale_storno_route(
    sale_id: UUID,
    body: SaleStornoCreate,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_WRITE.value))],
) -> FinancialEntryOut:
    try:
        row = await sale_service.create_storno_entry(
            session,
            user=current,
            sale_id=sale_id,
            counterpart_entry_id=body.counterpart_entry_id,
            amount=body.amount,
            data_competencia=body.data_competencia,
            data_pagamento=body.data_pagamento,
            status=body.status.value,
            description=body.description,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
    return financial_entry_to_out(row)
