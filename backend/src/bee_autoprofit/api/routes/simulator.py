from typing import Annotated

import httpx
from fastapi import APIRouter, Depends, HTTPException

from bee_autoprofit.api.deps import get_brasilapi_client, require_capability
from bee_autoprofit.api.schemas.simulator import (
    PurchaseSimulationRequest,
    PurchaseSimulationResponse,
)
from bee_autoprofit.application.brasilapi_fipe_service import (
    BrasilApiFipeError,
    primeira_linha_para_referencia_simulador,
)
from bee_autoprofit.application.fipe_dispatch import dispatch_get_fipe_preco
from bee_autoprofit.domain.capabilities import Capability
from bee_autoprofit.domain.purchase_simulator import simulate_purchase
from bee_autoprofit.infrastructure.models.user import User

router = APIRouter(prefix="/simulator", tags=["simulator"])


@router.post("/purchase", response_model=PurchaseSimulationResponse)
async def simulate_purchase_route(
    body: PurchaseSimulationRequest,
    http_client: Annotated[httpx.AsyncClient, Depends(get_brasilapi_client)],
    _current: Annotated[User, Depends(require_capability(Capability.SIMULATOR_USE.value))],
) -> PurchaseSimulationResponse:
    """Simula compra + custos + preço de venda (Épico I1). Não persiste dados."""
    ref = body.reference_fipe_price
    resolvido_api = False
    codigo_usado: str | None = None
    tabela_util: int | None = None
    mes_ref: str | None = None
    modelo_resumo: str | None = None
    variantes: int | None = None

    if ref is None and body.fipe_codigo:
        try:
            rows = await dispatch_get_fipe_preco(
                http_client, body.fipe_codigo, body.fipe_tabela_referencia
            )
        except BrasilApiFipeError as e:
            raise HTTPException(status_code=e.status_code, detail=e.message) from e
        ref, row = primeira_linha_para_referencia_simulador(rows)
        resolvido_api = True
        codigo_usado = body.fipe_codigo
        tabela_util = body.fipe_tabela_referencia
        mes_ref = str(row["mesReferencia"]).strip() if row.get("mesReferencia") else None
        marca = str(row.get("marca", "")).strip()
        modelo = str(row.get("modelo", "")).strip()
        modelo_resumo = f"{marca} {modelo}".strip() or None
        variantes = len(rows)

    r = simulate_purchase(
        purchase_amount=body.purchase_amount,
        estimated_additional_costs=body.estimated_additional_costs,
        expected_sale_price=body.expected_sale_price,
        reference_fipe_price=ref,
    )
    return PurchaseSimulationResponse(
        total_estimated_cost=r.total_estimated_cost,
        expected_sale_price=r.expected_sale_price,
        estimated_gross_profit=r.estimated_gross_profit,
        margin_percent_on_sale=r.margin_percent_on_sale,
        roi_percent_on_invested=r.roi_percent_on_invested,
        viability=r.viability,
        margin_note=r.margin_note,
        fipe_delta_vs_expected_sale=r.fipe_delta_vs_expected_sale,
        fipe_comparison_note=r.fipe_comparison_note,
        fipe_resolvido_via_brasilapi=resolvido_api,
        fipe_codigo_consultado=codigo_usado,
        fipe_tabela_referencia_utilizada=tabela_util,
        fipe_mes_referencia=mes_ref,
        fipe_modelo_resumo=modelo_resumo,
        fipe_variantes_retornadas=variantes,
    )
