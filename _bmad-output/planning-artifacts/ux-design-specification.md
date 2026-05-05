---
title: UX — Bee AutoProfit / LojaParola
version: "1.0"
date: 2026-04-23
prd_ref: ./bee-autoprofit-prd.md
architecture_ref: ./bee-autoprofit-architecture.md
document_output_language: Portugues Brazil
---

# Especificação UX (nível produto)

Documento **lean** para alinhar IA e equipa nas decisões de interface. Deriva principalmente do PRD (`bee-autoprofit-prd.md`). Não substitui pesquisa com utilizadores nem designs de alta fidelidade.

---

## 1. Princípios de experiência

1. **Clareza financeira:** o utilizador deve sempre saber se está a ver **caixa** ou **competência** (rótulos persistentes, sem mistura silenciosa).
2. **Poucos cliques** nos fluxos diários (lista veículos, lançamento, caixa do dia).
3. **Feedback imediato:** erros de validação (transição de estado inválida, permissões) com mensagens acionáveis, não falhas genéricas.
4. **Responsivo:** uso em loja (desktop/tablet/mobile browser); **PWA** opcional como atalho, não obrigação.

---

## 2. Perfis e personalização da shell

| Perfil | Necessidades de navegação |
|--------|---------------------------|
| Admin | Configuração loja, utilizadores, permissões, metas, custos da loja, rateio |
| Vendedor | Veículos (âmbito configurável), simulador, rentabilidade |
| Gerente / Assistente | Conforme matriz RBAC |

**Shell:** tema claro/escuro persistente; rotas protegidas; áreas sensíveis (finanças completas, estorno) condicionadas a capability.

---

## 3. Fluxos críticos (mapa)

### 3.1 Identidade

- Login, registo (fluxo já definido no produto), recuperação de senha quando SMTP configurado — estados claros (e-mail enviado, token inválido, expirado).

### 3.2 Ciclo do veículo

- Lista / filtros por estado (`rascunho` … `vendido`).
- Detalhe do veículo: transições válidas apenas; ao entrar em `em_preparacao`, **motivo + descrição obrigatórios**.
- **Venda:** apenas de `disponivel`; confirmar antes de operações irreversíveis onde fizer sentido.

### 3.3 Financeiro global

- Lançamentos com **duas datas** visíveis (competência vs pagamento).
- Relatórios/dashboards: **selector explícito** modo caixa vs competência (PRD §7.2).

### 3.4 Caixa do dia (PRD §7.5)

- Vista por **data civil** (`business_date`): abertura, movimentos do dia (quitados), saldo esperado vs conferência física, diferença destacada.
- Lista imprimível para arquivo; histórico de dias recentes com mudança rápida de data.

### 3.5 Custos da loja e rateio mensal

- Despesas da loja editáveis; marcação **fora do rateio** onde aplicável.
- Secção rateio: escolha do mês, executar/reexecutar, tabela por veículo com ligação ao detalhe.

### 3.6 Venda e estorno

- Estado **Vendido** imutável na UI de transição.
- Estorno como fluxo financeiro na ficha: lançamentos, totais, formulário de estorno vinculado; utilizador sem permissão vê apenas resumo (comportamento 403 documentado nos épicos).

### 3.7 Simulador e FIPE

- Simulador **stateless**: inputs claros; FIPE como referência com override manual sempre visível.
- Indicadores de viabilidade legíveis (margem, lucro, deltas vs referência).

### 3.8 Dashboard

- Overview + tabela de rentabilidade (ordenável); colunas FIPE quando dados existirem na ficha; nota de política (“referência, não decisão única”).
- Sem nova chamada FIPE no dashboard quando o PRD mandar usar apenas dados persistidos (J2).

### 3.9 PWA

- Instalação opcional (Chrome/Edge); iOS com instrução “Adicionar ao ecrã inicial”; SW mínimo — expectativas de offline **baixas**, evitar prometer cache completo.

---

## 4. Acessibilidade e qualidade (mínimo)

- Contraste razoável nos dois temas; foco visível em botões e campos de formulário.
- Tabelas financeiras: cabeçalhos associados a colunas; valores monetários com formatação locale consistente.
- Mensagens de erro associadas a campos (`aria-invalid` / texto ligado onde se usar React de forma standard).

---

## 5. Evolução recomendada

- Testes moderados com 1–2 utilizadores da loja nos fluxos: **caixa do dia**, **rateio**, **simulador**.
- Se o produto crescer, derivar deste documento wireframes por área ou usar o workflow BMAD **`bmad-create-ux-design`** para sessões guiadas mais profundas.

---

**Fim da especificação UX**
