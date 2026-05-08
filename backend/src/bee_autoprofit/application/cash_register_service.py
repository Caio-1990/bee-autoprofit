from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from bee_autoprofit.infrastructure.models.bank_account import BankAccount
from bee_autoprofit.infrastructure.models.cash_register import CashRegister
from bee_autoprofit.infrastructure.models.financial_entry import FinancialEntry
from bee_autoprofit.infrastructure.models.user import User


BANK_CATALOG: tuple[tuple[str | None, str, str], ...] = (
    ("001", "Banco do Brasil", "corrente"),
    ("033", "Santander", "corrente"),
    ("104", "Caixa Econômica Federal", "corrente"),
    ("237", "Bradesco", "corrente"),
    ("341", "Itaú", "corrente"),
    ("260", "Nubank", "corrente"),
    ("077", "Banco Inter", "corrente"),
    ("212", "Banco Original", "corrente"),
    (None, "Caixa Físico", "caixa_fisico"),
)


def _utcnow() -> datetime:
    return datetime.now(UTC)


async def list_bank_accounts(session: AsyncSession, *, user: User, include_inactive: bool = False) -> list[BankAccount]:
    stmt = select(BankAccount).where(BankAccount.tenant_id == user.tenant_id)
    if not include_inactive:
        stmt = stmt.where(BankAccount.is_active.is_(True))
    stmt = stmt.order_by(BankAccount.nickname.asc(), BankAccount.bank_name.asc())
    return list((await session.execute(stmt)).scalars().all())


def bank_catalog() -> list[dict[str, str | None]]:
    return [
        {"bank_code": code, "bank_name": name, "account_type_default": acc_type}
        for code, name, acc_type in BANK_CATALOG
    ]


async def create_bank_account(
    session: AsyncSession,
    *,
    user: User,
    bank_code: str | None,
    bank_name: str,
    branch: str | None,
    account_number: str | None,
    account_type: str,
    nickname: str,
) -> BankAccount:
    row = BankAccount(
        tenant_id=user.tenant_id,
        bank_code=bank_code.strip() if bank_code else None,
        bank_name=bank_name.strip(),
        branch=branch.strip() if branch else None,
        account_number=account_number.strip() if account_number else None,
        account_type=account_type,
        nickname=nickname.strip(),
        is_active=True,
        created_at=_utcnow(),
        updated_at=_utcnow(),
    )
    session.add(row)
    await session.flush()
    await session.refresh(row)
    return row


async def get_bank_account(session: AsyncSession, *, user: User, bank_account_id: UUID) -> BankAccount | None:
    row = await session.get(BankAccount, bank_account_id)
    if row is None or row.tenant_id != user.tenant_id:
        return None
    return row


async def update_bank_account(session: AsyncSession, *, user: User, row: BankAccount, patch: dict) -> BankAccount:
    if "bank_code" in patch:
        row.bank_code = patch["bank_code"].strip() if patch["bank_code"] else None
    if "bank_name" in patch and patch["bank_name"]:
        row.bank_name = patch["bank_name"].strip()
    if "branch" in patch:
        row.branch = patch["branch"].strip() if patch["branch"] else None
    if "account_number" in patch:
        row.account_number = patch["account_number"].strip() if patch["account_number"] else None
    if "account_type" in patch and patch["account_type"]:
        row.account_type = str(patch["account_type"])
    if "nickname" in patch and patch["nickname"]:
        row.nickname = str(patch["nickname"]).strip()
    if "is_active" in patch and patch["is_active"] is not None:
        row.is_active = bool(patch["is_active"])
    row.updated_at = _utcnow()
    await session.flush()
    await session.refresh(row)
    return row


async def deactivate_bank_account(session: AsyncSession, *, row: BankAccount) -> None:
    row.is_active = False
    row.updated_at = _utcnow()
    await session.flush()


async def get_open_cash_register_for_account(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    bank_account_id: UUID,
) -> CashRegister | None:
    stmt = (
        select(CashRegister)
        .where(
            CashRegister.tenant_id == tenant_id,
            CashRegister.bank_account_id == bank_account_id,
            CashRegister.status == "aberto",
        )
        .order_by(CashRegister.opened_at.desc())
    )
    return (await session.execute(stmt)).scalars().first()


async def open_cash_register(
    session: AsyncSession,
    *,
    user: User,
    bank_account_id: UUID,
    opening_balance: Decimal,
    notes: str | None,
) -> CashRegister:
    bank = await get_bank_account(session, user=user, bank_account_id=bank_account_id)
    if bank is None:
        raise ValueError("Conta bancária não encontrada.")
    if not bank.is_active:
        raise ValueError("Conta bancária desativada.")
    existing = await get_open_cash_register_for_account(
        session,
        tenant_id=user.tenant_id,
        bank_account_id=bank_account_id,
    )
    if existing is not None:
        raise ValueError("Já existe caixa aberto para esta conta.")
    row = CashRegister(
        tenant_id=user.tenant_id,
        bank_account_id=bank_account_id,
        opened_at=_utcnow(),
        opened_by_user_id=user.id,
        opening_balance=opening_balance,
        status="aberto",
        notes=notes.strip() if notes else None,
    )
    session.add(row)
    await session.flush()
    await session.refresh(row)
    return row


async def list_cash_registers(
    session: AsyncSession,
    *,
    user: User,
    status: str | None = None,
    bank_account_id: UUID | None = None,
) -> list[CashRegister]:
    stmt = select(CashRegister).where(CashRegister.tenant_id == user.tenant_id)
    if status:
        stmt = stmt.where(CashRegister.status == status)
    if bank_account_id is not None:
        stmt = stmt.where(CashRegister.bank_account_id == bank_account_id)
    stmt = stmt.order_by(CashRegister.opened_at.desc())
    return list((await session.execute(stmt)).scalars().all())


async def get_cash_register(session: AsyncSession, *, user: User, cash_register_id: UUID) -> CashRegister | None:
    row = await session.get(CashRegister, cash_register_id)
    if row is None or row.tenant_id != user.tenant_id:
        return None
    return row


async def _cash_register_movement(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    cash_register_id: UUID,
) -> tuple[Decimal, Decimal]:
    stmt = select(FinancialEntry).where(
        FinancialEntry.tenant_id == tenant_id,
        FinancialEntry.cash_register_id == cash_register_id,
    )
    rows = list((await session.execute(stmt)).scalars().all())
    entradas = Decimal("0")
    saidas = Decimal("0")
    for row in rows:
        if row.tipo == "receita":
            entradas += row.amount
        else:
            saidas += row.amount
    return entradas, saidas


async def close_cash_register(
    session: AsyncSession,
    *,
    user: User,
    row: CashRegister,
    closing_balance: Decimal,
    notes: str | None,
) -> CashRegister:
    if row.status != "aberto":
        raise ValueError("Caixa já está fechado.")
    entradas, saidas = await _cash_register_movement(
        session,
        tenant_id=user.tenant_id,
        cash_register_id=row.id,
    )
    calculated = (row.opening_balance + entradas - saidas).quantize(Decimal("0.01"))
    discrepancy = (closing_balance - calculated).quantize(Decimal("0.01"))
    row.closing_balance = closing_balance
    row.calculated_balance = calculated
    row.discrepancy = discrepancy
    row.closed_at = _utcnow()
    row.closed_by_user_id = user.id
    row.status = "fechado"
    row.notes = notes.strip() if notes else row.notes
    await session.flush()
    await session.refresh(row)
    return row


async def list_cash_register_movements(
    session: AsyncSession,
    *,
    user: User,
    cash_register_id: UUID,
) -> list[FinancialEntry]:
    stmt = (
        select(FinancialEntry)
        .where(
            and_(
                FinancialEntry.tenant_id == user.tenant_id,
                FinancialEntry.cash_register_id == cash_register_id,
            )
        )
        .order_by(FinancialEntry.data_competencia.desc(), FinancialEntry.id.desc())
    )
    return list((await session.execute(stmt)).scalars().all())
