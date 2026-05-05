# PRD — Bee AutoProfit

**Versão:** 1.9  
**Data:** 2026-05-04  
**Fonte:** especificação acordada em sessão de discovery (thread)

**Alterações v1.1:** documentado o **caixa do dia** (sessão diária, conferência, listagem e impressão) alinhado à implementação; acrescentada **síntese de estado** face ao restante PRD (o que já existe no produto vs o que continua roadmap).

**Alterações v1.2:** PWA (épico L, história L2) alinhado à implementação — **web app manifest** com ícones 192/512, **service worker** mínimo, registo só em `production`; instalação via `beforeinstallprompt` (Chrome/Edge) e dica iOS; §17 actualizado.

**Alterações v1.3:** **Rateio mensal (G)** alinhado à UI — `FinancePage`: ver carregar/executar rateio por mês, tabela por veículo, lançamentos da loja com exclusão de rateio editável; §17 actualizado.

**Alterações v1.4:** **Simulador de compra (I1)** com ecrã dedicado — `GET` navegação `/simulator`, `POST` existente; §17 actualizado.

**Alterações v1.5:** **Dashboard (K1)** — `GET /dashboard/vehicle-profitability` + tabela no ecrã **Dashboard** (rentabilidade por venda no mês, ordenação, tempo em stock); PRD §11; §17 actualizado.

**Alterações v1.6:** **J2** — tabela de rentabilidade com **comparativo FIPE** a partir da referência na ficha (Δ, %, posição); nota de política; sem nova chamada à API FIPE no dashboard; §17 actualizado.

**Alterações v1.7:** **H3** — **estorno** visível na ficha do veículo (Vendido): lançamentos, totais, registo de estorno; `GET /vehicles/{id}/sale`; PRD §7.4; §17 actualizado.

**Alterações v1.8:** **B2 + L2** — recuperação de senha com envio real por **Resend** e fallback por **SMTP** (`MAIL_FROM`, `SMTP_*`, `PUBLIC_APP_URL`), e PWA com ícones `any`/`maskable` alinhados ao branding **Bee AutoProfit**; documentação operacional actualizada (backend/frontend README e artefacto de implementação).

**Alterações v1.9:** **Onboarding de loja (superadmin)** — cadastro de novo tenant e primeiro utilizador **admin** mediante **convite** emitido por utilizador com papel de plataforma (`is_superadmin` + capability `superadmin.manage`); convite fixa **nome da loja**, **CNPJ** (único por tenant, validado no domínio) e **e-mail** do admin; token do convite é hash na BD; registo público pode exigir convite via env (`REGISTRATION_REQUIRES_INVITE`); header opcional `X-Bee-Superadmin-Secret` no endpoint de emissão quando `SUPERADMIN_SECRET` está definido; primeiro admin criado com **2FA obrigatório a configurar** (`force_2fa_setup`); migração Alembic head **`20260504_0018`**. §12, §16 e §17 actualizados.

---

## 1. Resumo executivo

**Bee AutoProfit** é um SaaS de **gestão financeira e rentabilidade por veículo** para revendas de carros e motos usados. O núcleo do produto é tratar cada veículo como “matéria-prima” com ciclo rastreável (compra → preparação → venda), com **CMV**, **margem**, **lucro**, **rateio de custos da loja**, **simulação pré-compra** e **integração com referência de mercado (FIPE via API pública, ex.: BrasilAPI)**.

**Proposta de valor:** o dono da loja sabe **quanto ganha por carro**, decide melhor **compras e descontos** e tem **visão financeira** clara (caixa vs competência).

---

## 2. Objetivos e métricas de sucesso

### 2.1 Objetivos de produto

- Rentabilidade **precisa por veículo** (não apenas “caixa geral”).
- Tomada de decisão na **compra** (simulador + FIPE + custos estimados).
- Operação diária com **poucos cliques** e UI moderna (web responsiva, opção de instalação PWA via navegador — sem dependência de lojas de app).
- Base técnica para **multi-tenant**, **multi-utilizador**, **RLS**, evolução futura (integrações, ML).

### 2.2 Métricas de sucesso (indicativas)

- Redução de divergência entre perceção e números (a validar com utilizadores).
- Tempo para obter **margem/lucro por veículo** após lançamentos.
- Adoção de **simulador** e **consulta FIPE** nos fluxos de compra.

---

## 3. Público-alvo e perfis

### 3.1 Utilizadores

- **Admin (dono):** configura loja, utilizadores, permissões, metas, comissões, custos da loja.
- **Vendedor:** simula descontos, consulta rentabilidade e histórico de custos (âmbito configurável pelo admin).
- **Gerente / Assistente:** operações conforme permissões.

### 3.2 Multi-tenant e multi-utilizador

- Sistema construído **desde o início** preparado para **multi-tenant**.
- Dentro do tenant (loja): **vários utilizadores** com perfis e permissões.

---

## 4. Fora de escopo / fase posterior (explícito)

- **Supabase** (não utilizar).
- **Lógica crítica no PostgreSQL** (evitar procedures/triggers complexas); regras no **backend**.
- **ML** (preço, risco, etc.): apenas **preparação estrutural** / dados históricos — não obrigatório na primeira entrega funcional.
- Integrações (CRM tipo Revenda Mais, WhatsApp Meta / Evolution / Z-API / AuZap): **arquitetura extensível** (adapters); implementação concreta pode ser faseada.

---

## 5. Requisitos não funcionais

### 5.1 Stack (definida)

| Camada | Escolha |
|--------|---------|
| Backend | Python, **FastAPI**, organização modular, **DDD leve** |
| Base de dados | **PostgreSQL**, normalizado, preparado para multi-tenant |
| Frontend (sugestão) | **React** + **Tailwind** (ou equivalente), responsivo, tema **claro/escuro** |
| Infra | VPS com PostgreSQL e pgAdmin; desenho pensado para escalar |

**Diretriz técnica:** responsabilidade da **lógica de negócio sempre no backend**, não no banco.

### 5.2 Segurança

- **JWT** para autenticação.
- Fluxos: **login**, **cadastro**, **esqueci minha senha** (canal de e-mail na implementação).
- **RLS (Row Level Security)** alinhado a tenant e políticas de acesso.
- **Secrets** não expostos no frontend.

### 5.3 Observabilidade

- Logs estruturados (padrão a definir na implementação).

---

## 6. Domínio principal — Veículo e ciclo de vida

### 6.1 Estados válidos

| Estado | Descrição |
|--------|-----------|
| `rascunho` | **Pipeline pré-estoque** — intenção de compra, análise, negociação; veículo **não** entrou fisicamente no estoque |
| `em_preparacao` | Preparação / bloqueio operacional (manutenção, estética, etc.) |
| `disponivel` | Pronto para venda |
| `vendido` | Terminal (operacional) |
| `cancelado` | Terminal |

### 6.2 `rascunho`, estoque e KPIs

- Em `rascunho`, o veículo **não participa** de:
  - rateio de custos da loja;
  - KPIs de **tempo em estoque** (métricas operacionais de parado na loja).
- **`stock_start`:** timestamp da **primeira transição** de `rascunho` para `em_preparacao` **ou** `disponivel`.
- A partir de `stock_start`, o veículo está no **estoque operacional** para fins de métricas e custos conforme regras deste documento.

### 6.3 Transições permitidas

| De | Para | Permitido |
|----|------|-------------|
| `rascunho` | `em_preparacao` | Sim |
| `rascunho` | `disponivel` | Sim |
| `em_preparacao` | `disponivel` | Sim |
| `disponivel` | `em_preparacao` | Sim (reabertura para ajustes) |
| `disponivel` | `vendido` | Sim |
| Qualquer | `cancelado` | Sim |

### 6.4 Regras de negócio críticas

- **Venda apenas a partir de `disponivel`.**  
  **Não** permitido: `em_preparacao → vendido`, `rascunho → vendido`.  
  **Justificativa:** consistência operacional, KPIs fiáveis (preparação vs prateleira), espelho do fluxo real da loja.

- **`vendido` é estado terminal e imutável.**  
  **Não** permitido: `vendido → cancelado`. Reversões de venda tratam-se por **eventos financeiros** (estorno, devolução), não por mudança de estado.

- **`cancelado` é terminal** — não retorna a estados anteriores; novo negócio exige **novo** registo de veículo.

- **`rascunho → cancelado`:** intenção abortada / negociação não concretizada.  
  Estes registos **não** entram em KPIs operacionais nem em rateio; servem para histórico e análise futura de pipeline.

### 6.5 Preparação / bloqueio

- Toda transição **para** `em_preparacao` (incluindo `disponivel → em_preparacao`) exige **motivo obrigatório** e **descrição** do problema ou ação (ex.: pintura, mecânica, estética).

### 6.6 Rastreabilidade (event sourcing leve)

Cada mudança de estado deve gerar registo com:

- `vehicle_id`
- `estado_origem`, `estado_destino`
- `timestamp`
- motivo/descrição quando aplicável

**Diretriz:** KPIs calculados no **backend** a partir do histórico; **nunca** depender só do estado atual.

### 6.7 KPIs derivados (definições)

- **Tempo total em estoque (operacional):** de `stock_start` até `vendido` — alinhado ao insight “do início do estoque até à venda” (exclui tempo em `rascunho`).
- **Tempo em preparação:** soma dos períodos em `em_preparacao` (inclui múltiplas entradas).
- **Tempo disponível para venda:** intervalos em `disponivel` até `vendido`.
- **Tempo médio por etapa:** média apenas sobre veículos que **passaram** pela etapa; veículos **`cancelado`** excluídos das médias operacionais (opcional configurável no futuro).

### 6.8 Eventos principais (timestamps)

- Entrada no estoque operacional — primeira saída de `rascunho` (`stock_start`).
- Início de preparação — entrada em `em_preparacao`.
- Liberação para venda — entrada em `disponivel`.
- Venda — entrada em `vendido`.

---

## 7. Financeiro — lançamentos, caixa vs competência, estornos

### 7.1 Princípios

- **Estado do veículo** = evento **operacional**.
- **Lançamentos financeiros** = **resultado económico**.
- **Competência** = impacto económico do fato gerador; **caixa** = fluxo financeiro. Ambos coexistem; o utilizador deve perceber claramente o modo ativo nos relatórios.

### 7.2 Campos mínimos por lançamento

Todo lançamento financeiro relevante deve suportar, no mínimo:

| Campo | Significado |
|-------|-------------|
| `data_competencia` | Quando o fato económico ocorreu |
| `data_pagamento` | Quando houve movimentação de caixa (pode diferir; pendente quando aplicável) |
| `valor` | Montante |
| `tipo` | Receita ou despesa |
| `status` | Ex.: pendente, pago, recebido (enum na implementação) |
| `referência` | Veículo, custo fixo da loja, etc. |
| `vehicle_id` | Quando aplicável |

**Requisito de UI:** dashboard e relatórios permitem alternar **visão por caixa** vs **visão por competência**, de forma **explícita e intuitiva**, sem misturar os dois automaticamente.

### 7.3 Regras de competência (fato gerador)

- **Compra do veículo:** competência na **aquisição / entrada no estoque** (fato gerador acordado); caixa pode ser noutra data (parcelado, financiamento).
- **Venda:** competência na **data da venda** (fechamento do negócio); caixa pode ser à vista, parcelado ou financiado (datas distintas).
- **Despesas operacionais:** competência quando a despesa foi gerada/assumida; caixa na data de pagamento efetivo.

### 7.4 Estorno de venda (sem alterar estado)

- Estado `vendido` **permanece imutável**.
- **Não** utilizar campo booleano isolado (ex.: `is_estornado`) como fonte de verdade.
- “Venda estornada” na UI é **derivada** de lançamentos: existem movimentos vinculados à venda que representam **anulação total ou parcial** da receita.
- Modelagem: receita de venda + estorno/devolução; estornos referenciam explicitamente a **venda original** quando aplicável (IDs de lançamento / agregado de venda).
- **UI:** na ficha do veículo «Vendido», indicador e tabela de lançamentos (incl. estornos) e formulário de `POST` de estorno vinculado à receita; sem alterar o estado.

### 7.5 Caixa do dia (sessão operacional) — *entregue no núcleo atual*

Complementa a visão **por fluxo de caixa** (§7.1) com uma **sessão civil por dia** na operação da loja:

- **Abertura / fecho** de sessão por `business_date`, com saldo inicial, saldo de fecho (conferência física), notas e estado (aberta / fechada).
- **Movimento do dia** alinhado a lançamentos **quitados** com `data_pagamento` nesse dia, com o mesmo recorte de visibilidade por tenant / veículo que o resto do financeiro.
- **Saldo esperado de fecho** (abertura + movimento) e **diferença de conferência** quando o fecho físico não coincide com o movimento.
- **Listagem detalhada** dos lançamentos que entram no caixa da data (competência vs pagamento visíveis na UI) e **impressão** da secção de caixa para arquivo / conferência.
- **Histórico** de sessões recentes com navegação rápida para outro dia.

*Nota de produto:* isto não substitui relatórios agregados por intervalo (caixa vs competência); posiciona-se como **ferramenta operacional diária** e auditoria de numerário.

---

## 8. Custos da loja e rateio

### 8.1 Lançamentos de custos da loja

- Custos fixos e variáveis (aluguel, seguro, alarme, energia, marketing, etc.).
- Custos parcelados suportados.
- Permitir **edição**, **ajustes retroativos** e correção de erros de lançamento.

### 8.2 Rateio (regras acordadas)

- Participam do rateio os veículos **ainda não vendidos** que já iniciaram estoque operacional (`stock_start` definido), **independentemente** de estarem `em_preparacao` ou `disponivel` — **bloqueado em preparação continua a “pesar”** na loja (espaço, recurso, custo).
- Veículos **vendidos** não participam de rateio futuro; permanecem para **histórico e análise**.
- **Base de rateio (MVP):** proporcional ao **tempo em estoque no período (mensal)** — dias no mês em que o veículo permaneceu no estoque **sem** estar vendido (detalhe de calendário e fechos mensais na implementação).

---

## 9. Cálculos, comissão e metas

### 9.1 Indicadores automáticos (direção)

- CMV total por veículo, preço de venda, lucro bruto/líquido, margem %, ROI (definições exatas na camada de domínio).
- Campo/configuração para **meta mensal** do proprietário, com visão geral e relação com **número de colaboradores** e **% de comissão** (flexibilidade na modelagem).

### 9.2 Comissão (configurável pelo admin)

- Percentual sobre **valor de venda**.
- Percentual sobre **lucro**.
- Valor fixo por venda (evolução / opcional).

### 9.3 Metas (definidas pelo admin)

- Podem basear-se em: receita, lucro, margem, quantidade de veículos vendidos.

### 9.4 Simulador de compra (diferencial)

**Inputs:** valor de compra, custos estimados, preço de venda esperado.  
**Outputs:** lucro estimado, margem, indicadores de viabilidade.  
Integração FIPE como **referência** para preço sugerido, limite de desconto e projeção — **nunca** única fonte de verdade para decisão crítica.

---

## 10. FIPE / referência de mercado (BrasilAPI ou similar)

### 10.1 Serviço

- Serviço dedicado (ex.: `fipe_service`), **cache**, tratamento de falhas, **fallback manual**.
- **Modo sem API:** sistema funciona com entrada manual.
- **Override manual** sempre permitido.
- **Nunca** depender exclusivamente da FIPE para cálculos críticos.

### 10.2 Funcionalidades

- Consulta por marca, modelo, ano.
- Retorno: valor FIPE atual, código FIPE, mês de referência.

### 10.3 Uso no produto

- **Cadastro:** sugerir valor FIPE; vincular código FIPE.
- **Dashboard:** comparar compra/venda vs FIPE; indicadores “comprado abaixo/acima da FIPE”, margem potencial referenciada à FIPE.
- **Simulador:** base para preço sugerido e limites — com override.

### 10.4 Evolução futura

- Histórico de FIPE, alertas, ML com FIPE como baseline (fora do núcleo obrigatório inicial).

---

## 11. Dashboard e relatórios

- Rentabilidade por veículo; veículos mais lucrativos e com prejuízo.
- Tempo médio em estoque; fluxo financeiro geral.
- Indicadores estratégicos e metas.
- Alternância clara: **caixa** vs **competência**.

---

## 12. Permissões e acesso

- **RBAC** com perfis iniciais: Admin, Vendedor, Gerente, Assistente.
- Admin: criar utilizadores, permissões, **âmbito de dados** (ex.: vendedor vê todos os veículos da loja vs apenas atribuídos) — **definido pelo admin**.
- Controlo via **JWT** + **RLS**; interface para ativar/desativar permissões por funcionalidade (checklist), conforme especificação de produto (sem pressa artificial de MVP mínimo — construção conforme instruções acordadas).
- **Superadmin (plataforma):** utilizador com flag `is_superadmin` na BD recebe a capability **`superadmin.manage`** (em conjunto com o restante RBAC do seu tenant, se aplicável). Serve para **emitir convites** de criação de nova loja (`POST /superadmin/registration-invites`), não substitui o admin da loja no dia-a-dia. O primeiro superadmin da instância é definido **operacionalmente** (ex.: `UPDATE` na BD ou procedimento interno); não faz parte do fluxo de registo público.

---

## 13. Integrações e ML (preparação)

- Arquitetura com **serviços/adapters** para CRM, WhatsApp (oficial e não oficial) e outros.
- **ML futuro:** previsão de margem, sugestão de preço, risco, histórico de vendas — requer dados limpos (estados + financeiro + tempo por etapa).

---

## 14. Critérios de aceitação globais (testáveis)

- Transições inválidas são rejeitadas; histórico de estado sempre persistido.
- `rascunho` excluído de rateio e de KPIs de tempo em estoque; `stock_start` na primeira saída de `rascunho`.
- Relatórios respeitam o modo selecionado (caixa vs competência) sem mistura silenciosa.
- Estorno não altera `vendido`; consistência entre lançamentos e indicadores derivados.
- Venda apenas com veículo em `disponivel`.

---

## 15. Riscos e dependências

- **RLS + multi-tenant + matriz de permissões:** exige bateria de testes de segurança.
- **Rateio com ajustes retroativos:** pode exigir reprocessamento mensal — estratégia na implementação.
- **Provedor de e-mail** para recuperação de senha.
- **APIs externas (FIPE):** indisponibilidade mitigada por cache e manual.

---

## 16. Glossário

| Termo | Significado |
|-------|-------------|
| CMV | Custo da mercadoria vendida / custo total atribuído ao veículo |
| Competência | Regime pelo fato gerador económico |
| Caixa | Regime pelo movimento efetivo de dinheiro |
| FIPE | Referência de mercado (via API pública); complementa, não substitui política interna |
| Tenant | Loja / organização isolada no SaaS |
| Convite de registo | Registo pré-autorizado para criar **tenant + primeiro admin**; metadados: nome da loja, CNPJ, e-mail; token mostrado uma vez ao emitente, persistido só como hash |
| CNPJ (loja) | Identificador fiscal da loja no tenant; **único** no sistema; validação de dígitos no domínio |

---

## 17. Estado de implementação (síntese vs este PRD)

Quadro orientador para planeamento — **não** substitui épicos/histórias nem código; deve ser revisto quando módulos mudarem.

| Tema (PRD) | Situação típica no código | Observação |
|------------|---------------------------|------------|
| Fundação, API, PostgreSQL, migrações | **Implementado** | Manter testes e docs de ambiente alinhados. |
| Multi-tenant + RLS | **Implementado** com matriz em evolução | Exige bateria contínua de testes de isolamento (risco PRD §15). |
| Identidade (login, JWT, registo) | **Implementado** | `GET /auth/registration-status`; registo com ou sem convite conforme `REGISTRATION_REQUIRES_INVITE`; validação de convite (e-mail, CNPJ, nome da loja); convite consumido em `used_at`. |
| Onboarding de loja (superadmin → convite → primeiro admin) | **Implementado** | `POST /superadmin/registration-invites`; tenant com `cnpj`; UI `SuperadminInvitesPage`; primeiro admin com `force_2fa_setup`; migração **`20260504_0018`**. |
| Recuperação de senha por e-mail | **Depende de SMTP / env** | PRD §15 — sem provedor configurado, fluxo fica incompleto em produção. |
| RBAC / capabilities / âmbito veículos | **Parcial a completo** por funcionalidade | UI admin “checklist” pode ser faseada (PRD §12). |
| Veículos, estados, histórico, KPIs tempo | **Implementado** no núcleo | Afinar regras e relatórios conforme uso real. |
| Lançamentos competência + caixa (relatórios) | **Implementado** | Modo explícito na UI de relatórios. |
| **Caixa do dia** (sessão, conferência, lista, impressão) | **Implementado** | Ver §7.5. |
| CMV por veículo, categorias custo | **Parcial** | Custos no veículo e categorias; evolução de relatórios por veículo. |
| Custos da loja + rateio mensal | **Implementado** (API + `FinancePage`: executar/ver rateio, editar exclusão do rateio em despesas sem veículo) | PRD §8 / épico G; reexecutar após corrigir lançamentos. |
| Venda, comissão, metas | **Parcial** | Venda e métricas; comissão/metas conforme matriz de produto. |
| Estorno financeiro (sem mudar `vendido`) | **Implementado (núcleo)** | Lançamentos + ficha do veículo (H3); evolução possível (notificações, relatório global de estornos). |
| Simulador de compra | **Implementado** (ecrã `SimulatorPage`, API `POST /simulator/purchase`) | PRD §9.4; não persiste veículo. |
| FIPE / referência mercado | **Implementado** em fluxos principais | Cache, fallback, cadastro, simulador; **dashboard (J2):** comparativo venda vs ref. na ficha na tabela de rentabilidade. |
| Dashboard agregado | **Parcial a forte** | Overview + **tabela de rentabilidade** com **FIPE (J2)** e CMV; drill-down extra / histórico FIPE alargado podem ainda ser roadmap. |
| Shell, tema, PWA | **Implementado** | Tema, rotas, manifest + SW mínimo, botão «Instalar app» / ecrã (épico L — L1/L2). |
| Integrações CRM/WhatsApp | **Arquitetura (stubs)** | PRD §13 / épico M — implementações concretas fora do núcleo. |
| ML / histórico FIPE avançado | **Fora do núcleo** | Roadmap posterior. |

---

**Fim do PRD**
