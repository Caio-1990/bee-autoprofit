from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.api.deps import get_db_with_tenant, require_capability
from bee_autoprofit.api.schemas.finance import (
    FinancialEntryDeleteIn,
    FinancialEntryEditHistoryItemOut,
    FinancialEntryEditIn,
    FinancialEntryOut,
    FinancialEntrySeriesEditIn,
    FinancialEntrySeriesItemOut,
    FinancialEntrySeriesPreviewOut,
    financial_entry_to_out,
)
from bee_autoprofit.application import finance_service
from bee_autoprofit.domain.capabilities import Capability
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/finance/financial-entries", tags=["finance"])


@router.patch("/{entry_id}", response_model=FinancialEntryOut)
async def edit_financial_entry_with_audit(
    entry_id: UUID,
    body: FinancialEntryEditIn,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(require_capability(Capability.FINANCIAL_ENTRIES_EDIT.value)),
    ],
) -> FinancialEntryOut:
    row = await finance_service.get_entry_for_user(session, user=current, entry_id=entry_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lançamento não encontrado.",
        )
    patch: dict[str, object | None] = {}
    if body.description is not None:
        patch["description"] = body.description
    if body.amount is not None:
        patch["amount"] = body.amount
    if body.category_id is not None:
        patch["vehicle_cost_category_id"] = body.category_id
    if body.transaction_date is not None:
        patch["data_competencia"] = body.transaction_date
    if body.notes is not None and body.description is None:
        patch["description"] = body.notes
    try:
        updated = await finance_service.edit_entry_with_audit(
            session,
            user=current,
            entry=row,
            patch=patch,
            reason=body.reason,
        )
        return financial_entry_to_out(updated)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.get("/{entry_id}/edit-history", response_model=list[FinancialEntryEditHistoryItemOut])
async def list_financial_entry_edit_history(
    entry_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
) -> list[FinancialEntryEditHistoryItemOut]:
    row = await finance_service.get_entry_for_user(session, user=current, entry_id=entry_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lançamento não encontrado.",
        )
    history = await finance_service.list_edit_history(session, user=current, entry_id=entry_id)
    out: list[FinancialEntryEditHistoryItemOut] = []
    for edit, edit_user in history:
        out.append(
            FinancialEntryEditHistoryItemOut(
                id=edit.id,
                financial_entry_id=edit.financial_entry_id,
                edited_by_user_id=edit.edited_by_user_id,
                edited_by_user_name=edit_user.email if edit_user else None,
                edited_at=edit.edited_at,
                changes_json=edit.changes_json,
                reason=edit.reason,
                action=edit.action,
            )
        )
    return out


@router.get("/{entry_id}/series", response_model=list[FinancialEntrySeriesItemOut])
async def get_financial_entry_series(
    entry_id: UUID,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[User, Depends(require_capability(Capability.FINANCE_READ.value))],
) -> list[FinancialEntrySeriesItemOut]:
    row = await finance_service.get_entry_for_user(session, user=current, entry_id=entry_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lançamento não encontrado.",
        )
    if row.parent_entry_id is None and row.installment_total is None and row.series_kind == "pontual":
        return [
            FinancialEntrySeriesItemOut(
                id=row.id,
                installment_index=row.installment_index,
                installment_total=row.installment_total,
                data_competencia=row.data_competencia,
                data_pagamento=row.data_pagamento,
                amount=row.amount,
                status=row.status,
                can_delete=finance_service.entry_can_delete(row),
            )
        ]
    series = await finance_service.get_entry_series(session, user=current, entry=row)
    return [
        FinancialEntrySeriesItemOut(
            id=item.id,
            installment_index=item.installment_index,
            installment_total=item.installment_total,
            data_competencia=item.data_competencia,
            data_pagamento=item.data_pagamento,
            amount=item.amount,
            status=item.status,
            can_delete=finance_service.entry_can_delete(item),
        )
        for item in series
    ]


@router.post("/{entry_id}/series-preview", response_model=FinancialEntrySeriesPreviewOut)
async def preview_financial_entry_series_edit(
    entry_id: UUID,
    body: FinancialEntrySeriesEditIn,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(require_capability(Capability.FINANCIAL_ENTRIES_EDIT.value)),
    ],
) -> FinancialEntrySeriesPreviewOut:
    row = await finance_service.get_entry_for_user(session, user=current, entry_id=entry_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lançamento não encontrado.")
    try:
        data = await finance_service.preview_series_edit(
            session,
            user=current,
            entry=row,
            description=body.description,
            amount=body.amount,
            transaction_date=body.transaction_date,
            installment_total=body.installment_total,
            series_kind=body.series_kind.value if body.series_kind is not None else None,
        )
        return FinancialEntrySeriesPreviewOut(**data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.patch("/{entry_id}/series", response_model=FinancialEntryOut)
async def apply_financial_entry_series_edit(
    entry_id: UUID,
    body: FinancialEntrySeriesEditIn,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(require_capability(Capability.FINANCIAL_ENTRIES_EDIT.value)),
    ],
) -> FinancialEntryOut:
    row = await finance_service.get_entry_for_user(session, user=current, entry_id=entry_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lançamento não encontrado.")
    try:
        updated = await finance_service.apply_series_edit(
            session,
            user=current,
            entry=row,
            description=body.description,
            amount=body.amount,
            vehicle_id=body.vehicle_id,
            category_id=body.category_id,
            transaction_date=body.transaction_date,
            installment_total=body.installment_total,
            series_kind=body.series_kind.value if body.series_kind is not None else None,
            reason=body.reason,
        )
        return financial_entry_to_out(updated)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_financial_entry_with_audit(
    entry_id: UUID,
    body: FinancialEntryDeleteIn,
    session: Annotated[AsyncSession, Depends(get_db_with_tenant)],
    current: Annotated[
        User,
        Depends(require_capability(Capability.FINANCIAL_ENTRIES_DELETE.value)),
    ],
) -> None:
    row = await finance_service.get_entry_for_user(session, user=current, entry_id=entry_id)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lançamento não encontrado.",
        )
    try:
        await finance_service.delete_entry_with_audit(
            session,
            user=current,
            entry=row,
            reason=body.reason,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e
