# Bee AutoProfit - SaaS de Gestao para Loja de Veiculos

## Descricao curta (para cards e listagens)

O Bee AutoProfit e um sistema web para lojas de veiculos que centraliza operacao, financeiro e rentabilidade por veiculo. A plataforma permite controlar estoque, custos, vendas, comissoes, fluxo de caixa e indicadores em um painel moderno, com suporte a instalacao PWA (app via navegador).

## Descricao media (para pagina de servico)

O Bee AutoProfit foi desenvolvido para resolver um problema comum no mercado automotivo: saber com clareza quanto cada veiculo realmente gera de lucro. Em vez de olhar apenas o caixa geral, o sistema organiza o ciclo completo do veiculo (cadastro, preparacao, disponibilidade, venda e estorno), consolidando custos diretos, despesas da loja e performance comercial.

Com interface web responsiva e experiencia de app instalavel (PWA), o Bee AutoProfit entrega visao gerencial e operacional no mesmo ambiente. O resultado e mais controle de margem, decisao de compra com base em dados e melhor previsibilidade financeira para a loja.

## Descricao completa (para portfolio)

### Visao do produto

Bee AutoProfit e um SaaS multiusuario e multitenant para gestao financeira e de estoque de lojas de veiculos. O foco do produto e transformar dados operacionais em decisao: cada veiculo passa a ser acompanhado como unidade de rentabilidade.

### Problema que o projeto resolve

Muitas lojas registram compra e venda, mas nao conseguem enxergar com precisao:

- custo total por veiculo (CMV);
- impacto de despesas da loja na margem real;
- diferenca entre visao por competencia e visao por caixa;
- desempenho comercial com metas e comissoes;
- efeito de estornos sem perder historico.

### Solucao implementada

O Bee AutoProfit integra:

- autenticacao segura com JWT e recuperacao de senha por e-mail;
- controle de usuarios com permissoes por perfil;
- maquina de estados do veiculo (rascunho, preparacao, disponivel, vendido etc.);
- lancamentos financeiros com data de competencia e data de pagamento;
- calculo de CMV e resumo por veiculo;
- rateio mensal de custos da loja por dias em estoque;
- fechamento de venda, comissao e metas;
- estorno financeiro vinculado a venda, mantendo rastreabilidade;
- simulador de compra para apoiar decisao comercial;
- consulta FIPE com cache e fallback manual;
- dashboard com KPI de rentabilidade, margem e comparativos;
- PWA instalavel com icone customizado e experiencia mobile.

### Diferenciais do projeto

- foco em rentabilidade por veiculo, nao apenas em faturamento agregado;
- arquitetura preparada para crescimento (FastAPI + React + PostgreSQL);
- seguranca e isolamento de dados por tenant;
- experiencia moderna de produto digital (web + PWA);
- documentacao de produto e implementacao para continuidade tecnica.

### Stack tecnica

- Backend: Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL;
- Frontend: React, TypeScript, Vite;
- Autenticacao e seguranca: JWT, Argon2, RBAC;
- Integracoes: Resend/SMTP para e-mail, servico FIPE;
- Deploy/operacao: configuracao por ambiente e monitoramento por health/readiness.

### Publico-alvo

- lojas de veiculos usados e seminovos;
- operacao comercial com equipe de vendas;
- gestores que precisam de visao financeira e operacional integrada.

### Possibilidades de evolucao

- integracoes com CRM e WhatsApp;
- relatorios executivos avancados;
- automacoes de follow-up comercial;
- previsao de margem e recomendacoes com IA.

## Pitch pronto (texto para anuncio de freelance)

Desenvolvi o Bee AutoProfit, um sistema SaaS completo para lojas de veiculos que combina controle operacional e inteligencia financeira em uma unica plataforma. O projeto inclui autenticao segura, controle de equipe por permissoes, gestao do ciclo de vida do veiculo, controle de custos e vendas, simulador de compra, dashboard de rentabilidade e app instalavel via navegador (PWA). E uma solucao pensada para quem precisa sair do "achismo" e tomar decisoes com base em margem real por veiculo.
