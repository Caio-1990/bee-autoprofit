---
stepsCompleted:
  - step-01-document-discovery
  - step-02-prd-analysis
  - step-03-epic-coverage-validation
  - step-04-ux-alignment
  - step-05-epic-quality-review
  - step-06-final-assessment
outputFile: _bmad-output/planning-artifacts/implementation-readiness-report-2026-04-23.md
documentInventory:
  prd: _bmad-output/planning-artifacts/bee-autoprofit-prd.md
  architecture: _bmad-output/planning-artifacts/bee-autoprofit-architecture.md
  epics: _bmad-output/planning-artifacts/bee-autoprofit-epics-and-stories.md
  ux: null
assessedBy: bmad-check-implementation-readiness (Cursor Agent)
---

# Implementation Readiness Assessment Report

**Date:** 2026-04-23  
**Project:** LojaParola (Bee AutoProfit)

---

## Document Discovery (Etapa 1)

### Documentos incluídos nesta avaliação

| Tipo | Ficheiro | Notas |
|------|----------|--------|
| PRD | `planning-artifacts/bee-autoprofit-prd.md` | Relocalizado de `_bmad-output/` em 2026-04-23 para alinhar pastas. |
| Arquitetura | `planning-artifacts/bee-autoprofit-architecture.md` | Documento único (~7 KB). |
| Épicos e histórias | `planning-artifacts/bee-autoprofit-epics-and-stories.md` | Documento único (~14 KB). |
| UX | — | Nenhum ficheiro `*ux*.md` em `planning-artifacts`. |

### Duplicados (whole vs shard)

Não detetados: não coexistem versões inteiras e pastas shardadas para o mesmo tipo.

### Questões resolvidas pelo utilizador

- **[C]** Continuação confirmada; PRD (agora em `planning-artifacts/bee-autoprofit-prd.md`) aceite como fonte.

---

## PRD Analysis

### Functional Requirements Extracted

*O PRD não usa numeração FR1…; abaixo está a extração sistemática com IDs para rastreio.*

**FR1:** SaaS multi-tenant e multi-utilizador com isolamento por loja e RLS (§3.2, §5).  
**FR2:** Máquina de estados do veículo: `rascunho`, `em_preparacao`, `disponivel`, `vendido`, `cancelado` com semântica definida (§6.1).  
**FR3:** Em `rascunho`, exclusão de rateio e KPIs de tempo em stock; `stock_start` na primeira transição para `em_preparacao` ou `disponivel` (§6.2).  
**FR4:** Transições permitidas conforme tabela §6.3.  
**FR5:** Venda apenas a partir de `disponivel`; proibido `em_preparacao → vendido` e `rascunho → vendido` (§6.4).  
**FR6:** `vendido` e `cancelado` terminais; sem `vendido → cancelado`; sem reabrir `cancelado` (§6.4).  
**FR7:** `rascunho → cancelado` para intenção abortada; fora de KPIs operacionais e rateio (§6.4).  
**FR8:** Transição para `em_preparacao` exige motivo e descrição obrigatórios (§6.5).  
**FR9:** Histórico de mudanças de estado com `vehicle_id`, estados origem/destino, timestamp e motivo quando aplicável (§6.6).  
**FR10:** KPIs temporais derivados no backend a partir do histórico (tempo em estoque operacional, preparação, disponível, médias excluindo cancelados onde definido) (§6.7–6.8).  
**FR11:** Lançamentos financeiros com campos mínimos: `data_competencia`, `data_pagamento`, `valor`, `tipo`, `status`, `referência`, `vehicle_id` quando aplicável (§7.2).  
**FR12:** UI de dashboard e relatórios com alternância explícita entre visão caixa e competência, sem mistura silenciosa (§7.2).  
**FR13:** Regras de competência para compra, venda e despesas operacionais (§7.3).  
**FR14:** Estorno de venda sem alterar estado `vendido`; modelo por lançamentos; UI na ficha «Vendido» (§7.4).  
**FR15:** Caixa do dia: sessão por `business_date`, abertura/fecho, movimentos alinhados a quitados, conferência, listagem, impressão, histórico (§7.5).  
**FR16:** Custos da loja: fixos/variáveis, parcelados, edição e ajustes retroativos (§8.1).  
**FR17:** Rateio mensal: veículos não vendidos com `stock_start` em estoque operacional; base proporcional a dias no mês; vendidos exclusos de rateio futuro (§8.2).  
**FR18:** Indicadores automáticos: CMV, preço de venda, lucro, margem, ROI; metas e comissão configuráveis (% venda, % lucro, fixo opcional) (§9.1–9.3).  
**FR19:** Simulador de compra: inputs (compra, custos estimados, preço esperado); outputs (lucro, margem, viabilidade); FIPE como referência não exclusiva (§9.4).  
**FR20:** Serviço FIPE dedicado com cache, tratamento de falhas, fallback/manual; modo sem API (§10.1).  
**FR21:** Consulta FIPE por marca/modelo/ano; retorno valor atual, código FIPE, mês referência (§10.2).  
**FR22:** Uso de FIPE em cadastro (sugestão, vínculo código), dashboard (comparativos) e simulador (§10.3).  
**FR23:** Dashboard e relatórios: rentabilidade por veículo, rankings, tempo médio em stock, fluxo, metas, caixa vs competência (§11).  
**FR24:** RBAC com perfis iniciais; admin define âmbito de dados e permissões por funcionalidade (§12).  
**FR25:** Arquitetura extensível com adapters para integrações futuras (CRM, WhatsApp) (§13).  
**FR26:** Critérios de aceitação globais §14 (transições inválidas rejeitadas, histórico persistido, modos de relatório, estorno, venda só de `disponivel`).

**Total FRs:** 26

### Non-Functional Requirements Extracted

**NFR1:** Stack: Python FastAPI, PostgreSQL, frontend React + Tailwind (sugestão), responsivo, tema claro/escuro; infra VPS; DDD leve (§5.1).  
**NFR2:** Lógica de negócio no backend, não no BD; evitar procedures/triggers complexos (§4, §5.1).  
**NFR3:** Autenticação JWT; fluxos login, cadastro, esqueci minha senha por e-mail (§5.2).  
**NFR4:** RLS alinhado a tenant e políticas de acesso (§5.2).  
**NFR5:** Segredos não expostos no frontend (§5.2).  
**NFR6:** Logs estruturados (padrão na implementação) (§5.3).  
**NFR7:** Fora de escopo explícito: Supabase; ML na primeira entrega funcional (§4).  
**NFR8:** FIPE e e-mail: dependências e indisponibilidade mitigada (cache, manual; SMTP para reset) (§15).

**Total NFRs:** 8

### Additional Requirements / Constraints

- Integrações concretas (CRM, WhatsApp) podem ser faseadas; arquitetura extensível (§4, §13).  
- Rateio com retroativos pode exigir reprocessamento mensal — decisão na implementação (§15).  
- §17 do PRD documenta estado de implementação vs PRD (orientação, não substitui épicos).

### PRD Completeness Assessment

O PRD **v1.7** está **estruturado e detalhado**: domínio veículo, finanças, rateio, FIPE, dashboard, permissões e critérios de aceitação globais estão presentes. A secção §17 alinha produto documentalmente ao código, o que **reduz ambiguidade** para readiness. Fragilidades residuais: dependência de **SMTP** para completar B2 em produção; evoluções FIPE (histórico/alertas) marcadas como futuras.

---

## Epic Coverage Validation

### Epic FR Coverage Extracted

O documento de épicos **não contém um «FR Coverage Map» explícito**; a cobertura foi inferida por objetivos de épico e histórias.

| FR | Cobertura inferida |
|----|---------------------|
| FR1 | A (A3), B (B3) |
| FR2–FR10 | D |
| FR11–FR15 | E (E1–E4), H (H3) |
| FR16–FR17 | G |
| FR18 | F (F1), H (H1–H2), K |
| FR19 | I (I1) |
| FR20–FR22 | J (J1–J2) |
| FR23 | K (K1) |
| FR24 | C |
| FR25 | M (M1) |
| FR26 | Espalhado por critérios de aceitação em D, E, H |

### Coverage Matrix (resumo)

| FR | PRD (resumo) | Cobertura nos épicos | Estado |
|----|----------------|----------------------|--------|
| FR1–FR26 | Ver lista acima | Épicos A–M com histórias correspondentes | ✓ Rastreável |

### Missing FR Coverage

**FRs sem lacuna estrutural identificada:** todas as áreas principais do PRD mapeiam para pelo menos um épico/história.

**Notas (não são FR em falta, mas débito de produto):**

- **Comissão/metas/dashboard (FR18):** PRD §17 indica **«parcial»** — história **H2** existe, mas completude vs PRD depende de implementação contínua.  
- **Observabilidade (NFR6):** não há história dedicada a «logs estruturados»; pode ficar como critério transversal ou débito.

### Coverage Statistics

- **Total PRD FRs:** 26  
- **FRs com caminho nos épicos:** 26  
- **Cobertura documental:** 100% (com ressalvas de profundidade em NFR6 e áreas «parciais» do §17)

---

## UX Alignment Assessment

### UX Document Status

**Não encontrado** — nenhum `*ux*.md` nem pasta shardada em `planning-artifacts`.

### Alignment Issues

Sem documento UX dedicado, **não foi possível** validar jornadas, wireframes ou heurísticas contra PRD/arquitetura linha-a-linha. O PRD e os épicos (L, K, E, FinancePage, etc.) **prescrevem fortemente UI**, pelo que o desenho de experiência está **implicitamente** distribuído por esses artefactos.

### Warnings

- Para uma aplicação **web/PWA** com complexidade financeira e operacional, a ausência de **pacote UX** (fluxos críticos, padrões de componentes, acessibilidade) é um **risco de inconsistência** e retrabalho — recomenda-se documento UX ou checklist mínimo antes de escalar equipa.

---

## Epic Quality Review

### 🔴 Critical Violations (interpretação estrita «create-epics-and-stories»)

- **Épico A — «Fundação técnica e tenancy»:** foco predominantemente **técnico** (monorepo, Alembic, RLS técnico). Sob regras estritas do passo 5, isto equivale a **milestones de infraestrutura**, não resultados diretos para utilizador final.

### 🟠 Major Issues

- **Histórias em primeira pessoa «Como desenvolvedor»** (A1, A2, M1): valor de utilizador fraco; **M1** (stubs) é intencionalmente técnico.  
- **Matriz de rastreio FR explícita** ausente no ficheiro de épicos — cobertura existe, mas **rastreio formal** para auditorias é mais trabalhoso.

### 🟡 Minor Concerns

- Critérios de aceitação em formato **lista** em vez de BDD estrito (Given/When/Then) em várias histórias.  
- Dependências entre épicos estão **resumidas** no diagrama; não há violação clara de «forward dependency» dentro do mesmo épico.

### Recomendações de qualidade

1. Renomear/reempacotar **Épico A** como capacidades **orientadas a utilizador** onde possível (ex.: «Organização pode operar em ambiente isolado e seguro») mantendo tarefas técnicas como subtarefas, **ou** aceitar explicitamente épicos de fundação como excepção documentada.  
2. Adicionar secção **«Mapa FR → história»** opcional no doc de épicos para auditoria.  
3. Uniformizar ACs com cenários de erro explícitos onde ainda genéricos.

---

## Summary and Recommendations

### Overall Readiness Status

**NEEDS WORK**

### Critical Issues Requiring Immediate Action

1. ~~**Ausência de artefacto UX dedicado**~~ Mitigado com `ux-design-specification.md` (2026-04-23); rever em sprint se precisar de protótipos visuais.  
2. **Épico A** como epic «técnico» pode conflitar com políticas BMAD de valor-de-utilizador — alinhar com o processo interno (aceitar ou refactor narrativo).

### Recommended Next Steps

1. ~~**Mover ou copiar** `bee-autoprofit-prd.md` para `planning-artifacts/`~~ **Feito** (2026-04-23).  
2. ~~Executar **`bmad-generate-project-context`**~~ **Feito** — `_bmad-output/project-context.md`.  
3. ~~Doc UX leve~~ **Feito** — `planning-artifacts/ux-design-specification.md`.  
4. Prosseguir para **`bmad-sprint-planning`** quando quiserem iniciar a Fase 4 formalmente.

### Final Note

Esta avaliação identificou **riscos principalmente de processo e documentação UX**, não lacunas grandes de requisitos funcionais nos épicos. Os issues podem ser tratados antes ou em paralelo à Fase 4; a decisão de avançar **as-is** fica ao controlo de produto.

---

**Workflow:** `bmad-check-implementation-readiness` concluído. Para o menu geral BMad, use o skill `bmad-help`.
