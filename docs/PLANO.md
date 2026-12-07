# 🗺️ Plano de Construção — Dossiê do Futebol

> **Status:** Proposta inicial (2026-12-06), seguindo o [REGRAS_PROJETO.md](REGRAS_PROJETO.md) e a [ARQUITETURA.md](ARQUITETURA.md).
> **Estratégia:** Entregar o dossiê completo do **Palmeiras** (competições oficiais + amistosos) em fatias incrementais e testáveis.

---

## Fase 0 — Pacote Inicial e Base Executável ✅
**Objetivo:** Deixar o ambiente local rodando de ponta a ponta (Postgres + FastAPI + Angular vazio) com raiz limpa e regras de agente configuradas.
- [x] Criar `AGENTS.md`, `README.md`, `.gitignore`, `.env.example` e `docker-compose.yml` (portas 100% via `.env`).
- [x] Subir PostgreSQL no Docker Desktop e validar conexão.
- [x] Inicializar `backend/` (FastAPI + SQLAlchemy + Alembic + `ruff` + `pytest`) com endpoint `/api/health`.
- [x] Inicializar `frontend/` (Angular com estrutura de tema claro/escuro) consumindo `/api/health`.
- **Critério de pronto:** API e Angular sobem em `127.0.0.1`, lint/testes iniciais passam e o Alle valida a base.

---

## Fase 1 — Modelo de Dados e Pipeline de Ingestão (Palmeiras) ✅
**Objetivo:** Estruturar o banco de dados centrado em clube e provar a ingestão híbrida (API + histórico) sem duplicidades.
- [x] Criar migrações Alembic para `clubes`, `competicoes`, `edicoes_competicao`, `estadios`, `partidas`, `jogadores`, `participacoes_partida`, `conquistas`, `recordes`, `marcos_historicos` e `midias`.
- [x] Criar seed inicial do **Palmeiras** (dados base do clube e apelidos históricos como Palestra Itália).
- [x] Implementar conector **API-Football** (jogos recentes + amistosos) com cache/rate-limit e normalização de adversários.
- [x] Implementar importador histórico estruturado (JSON/CSV/parsers) para campanhas e amistosos antigos.
- [x] Implementar e testar a regra de **proteção contra sobrescrita** (`curado_manual = true`).
- **Critério de pronto:** Banco populado com amostra real do Palmeiras (jogos oficiais + amistosos + títulos) e testes unitários/integração de idempotência e não-sobrescrita passando.

---

## Fase 2 — API Pública de Consultas, Estatísticas e Recordes ✅
**Objetivo:** Expor os dados do dossiê com cálculos confiáveis e performáticos.
- [x] Endpoints do Clube (`GET /api/clubes/{slug}`): resumo, números gerais (jogos, vitórias, empates, derrotas, gols, aproveitamento) com filtro **Oficiais / Amistosos / Todos**.
- [x] Endpoints de Partidas (`GET /api/clubes/{slug}/partidas`): filtros por ano, competição, adversário, mando (casa/fora/neutro) e busca textual.
- [x] Endpoints de Confrontos Diretos (`GET /api/clubes/{slug}/adversarios`): histórico contra cada rival.
- [x] Endpoints de Conquistas, Recordes, Jogadores e Linha do Tempo Histórica.
- [x] Integração de Mídia (ScoreBat / YouTube / TheSportsDB) para retornar embeds de gols e imagens associadas.
- **Critério de pronto:** Suíte completa de testes unitários (cálculos e desempates) e integração (banco de teste isolado) verde.

---

## Fase 3 — Wireframes e Front-end Público (Angular) ✅
**Objetivo:** Construir a experiência pública do **Dossiê do Futebol** em tema claro e escuro.
- [x] **Wireframes aprovados antes do código** (`docs/design/wireframe-dossie-futebol.html`):
  1. Home / Hub do Clube (visão geral do Palmeiras, KPIs, filtro por ano e Oficiais/Amistosos);
  2. Lista e Detalhe de Partidas (com painel lateral fixo, súmula e vídeo/melhores momentos);
  3. Dashboards (aproveitamento por ano, gols pró vs contra, casa vs fora, categorias);
  4. Sala de Troféus / Conquistas;
  5. Confrontos Diretos, Recordes e Linha do Tempo Histórica.
- [x] Implementar componentes Angular com alternância de tema claro/escuro e layout widescreen responsivo.
- [x] Build de produção Angular e testes unitários sem erros.
- **Critério de pronto:** Todas as telas públicas navegáveis com dados reais do Palmeiras e aprovadas visualmente pelo Alle.

---

## Fase 4 — Área Administrativa e Curadoria ✅
**Objetivo:** Permitir que o Alle revise, corrija e enriqueça história, recordes, súmulas e mídias pelo próprio portal.
- [x] Autenticação administrativa (login, sessão segura HMAC, proteção de rotas no FastAPI e no Angular).
- [x] Telas de curadoria: criar/editar marcos históricos, recordes, escudos de clubes e links de vídeos/imagens.
- [x] Painel de ingestão: disparar sincronização de escudos (Wikimedia) e visualizar logs de execução.
- [x] Testes de segurança (rotas admin bloqueadas sem sessão, validação de entrada).
- **Critério de pronto:** Fluxo completo de edição protegida funcionando e verificado por testes de segurança.

---

## Fase 5 — Produção na VPS Hostinger ✅
**Objetivo:** Publicar o **Dossiê do Futebol** no ar com segurança, HTTPS e backup.
- [x] Criar `infra/` (Nginx proxy reverso, Docker Compose de produção, Dockerfiles, backup e script de deploy) e `docs/processos/DEPLOY.md`.
- [x] Documentar configuração de domínio, SSL (Let's Encrypt), variáveis de ambiente de produção e rate limiting no Nginx.
- [x] Criar rotina de backup automático do PostgreSQL (`infra/backup-postgres.sh`).
- [x] Auditoria final (`uvx pip-audit` e `npm audit --omit=dev`) e suíte completa verde.
- **Critério de pronto:** Infraestrutura pronta para deploy na VPS Hostinger quando autorizado pelo Alle.
