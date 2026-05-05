# Story F.1: Lançamentos de custo no veículo (CMV)

Status: done

**Chave:** `f-1-lancamentos-de-custo-no-veiculo`  
**Épico:** F — Custos diretos do veículo (CMV)  
**Fonte:** [bee-autoprofit-epics-and-stories.md](../planning-artifacts/bee-autoprofit-epics-and-stories.md) (F1)  
**Data do documento:** 2026-04-23

---

## Story

**Como** operacional, **quero** associar custos ao veículo, **para** compor o CMV.

## Acceptance Criteria (épicos)

1. **Totais por veículo na API** — `GET /api/v1/vehicles/{id}/cmv-summary` retorna `VehicleCmvSummaryOut` (compra no cadastro, despesas em lançamentos, por categoria, `cmv_total`, nota de duplicação). [ver `api/routes/vehicles.py`]
2. **Categorias configuráveis** — CRUD/listagem em `/finance/vehicle-cost-categories`; categorias padrão por tenant em `vehicle_cost_service.ensure_default_vehicle_cost_categories`. Slug validado (`a-z0-9_`).
3. **Lançamentos** — `POST /finance/entries` aceita `vehicle_id` + `vehicle_cost_category_id` para despesas no veículo; domínio valida vínculo categoria↔CMV (`validate_vehicle_cost_category_binding`).

**Estado:** funcionalidade **já presente** no repositório (brownfield). Esta história documenta o mapa para manutenção e para fechar o sprint status.

## Tasks / Subtasks

- [x] API categorias CMV — `vehicle_cost_service.py`, rotas em `finance.py`
- [x] Lançamentos com veículo + categoria — `finance_service.py`, `FinancePage.tsx`
- [x] Resumo CMV por veículo — `vehicle_cmv_service.py`, rota `cmv-summary`, `VehicleDetailPage.tsx`
- [x] Uso agregado (dashboard rentabilidade) — `dashboard_profitability_service.py`, `batch_cmv_total`

## Dev Notes

### Onde mexer em evoluções futuras

| Área | Ficheiros-chave |
|------|-----------------|
| Regra CMV / totais | `backend/src/bee_autoprofit/application/vehicle_cmv_service.py` |
| Categorias | `backend/src/bee_autoprofit/application/vehicle_cost_service.py`, modelo `VehicleCostCategory` |
| API financeira | `backend/src/bee_autoprofit/api/routes/finance.py`, `application/finance_service.py` |
| UI CMV na ficha | `frontend/src/pages/VehicleDetailPage.tsx` (secção «CMV estimado») |
| UI lançamentos + categoria | `frontend/src/pages/FinancePage.tsx` |

### PRD §17 (parcial CMV)

O PRD ainda classifica **«CMV por veículo, categorias custo»** como **parcial** — pode significar relatórios extra ou mais granularidade, não ausência do núcleo. Próximos incrementos: alinhar com produto antes de novas histórias.

### Testes

- Testes existentes em `backend/tests` — ao alterar regra CMV, cobrir `vehicle_cmv_service` e transações com `vehicle_id` + categoria.

### Referências

- [PRD §8–§9, §17](../planning-artifacts/bee-autoprofit-prd.md)
- [Arquitetura — modelo financeiro](../planning-artifacts/bee-autoprofit-architecture.md)
- [Project context](../project-context.md)

---

## Dev Agent Record

### Completion Notes

- História tratada como **concluída no código** na data acima; ficheiro criado para rastreio BMAD e onboarding.

### File List (implementação existente — referência)

- `backend/src/bee_autoprofit/application/vehicle_cmv_service.py`
- `backend/src/bee_autoprofit/application/vehicle_cost_service.py`
- `backend/src/bee_autoprofit/api/routes/vehicles.py` (`cmv-summary`)
- `backend/src/bee_autoprofit/api/routes/finance.py` (entries + categorias)
- `frontend/src/pages/VehicleDetailPage.tsx`
- `frontend/src/pages/FinancePage.tsx`
