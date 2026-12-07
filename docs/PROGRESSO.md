# 📈 Progresso — Dossiê do Futebol

> Registro vivo do que foi decidido, construído e validado em cada etapa.

## 📍 Estado Atual
- **Fase atual:** Fases 0 a 5 concluídas localmente; pronto para carga ampliada de dados do Palmeiras e deploy na VPS Hostinger quando o Alle autorizar.

---

## 🗓️ Histórico

### 2026-12-06 — Carga Histórica Completa do Palmeiras (1915–2026)
- Criado conector e parser completo do Verdazzo (`backend/ingestao/verdazzo.py`) cobrindo competições oficiais, amistosos e escudos dos adversários.
- Importados **6.624 novos jogos** (1915 a 2026) + **16 jogos/24 títulos/7 marcos/6 recordes/22 participações de ídolos** históricos (`palmeiras_historico.json`), mantendo proteção contra sobrescrita (`curado_manual=True`).
- Criado conector de vídeos (`backend/ingestao/videos.py`) com filtro anti-pós-jogo: **547 partidas** (2019–2026) vinculadas a melhores momentos no YouTube.
- Adicionadas classificação **Por Torneio** (`/api/clubes/{slug}/torneios`), estatísticas de **Treinadores & Dirigentes** (`pessoas_clube`, 50 treinadores do Verdazzo + 11 presidentes/diretores), **Ficha Técnica de Jogadores** (`/api/jogadores/{slug}`, 200+ jogadores históricos + escalações 2025–2026 com fotos, gols reais, posição, idade, altura e peso em 59 perfis), paginação na tabela de Partidas, filtro "Incluir sem placar", painel Admin organizado em abas com botão de atualização e atalhos `.bat`.

### 2026-12-06 — Fase 5: Infraestrutura de Produção (`captacao-leads-vps`) e Auditoria Final
- Inspecionada em modo somente leitura a VPS real `captacao-leads-vps` (`/opt/edge`, redes Docker e templates do `edge-nginx`).
- Adaptados [Dockerfile.backend](../infra/Dockerfile.backend), [Dockerfile.frontend](../infra/Dockerfile.frontend), [web-nginx.conf.template](../infra/web-nginx.conf.template), [docker-compose.prod.yml](../infra/docker-compose.prod.yml), [.env.prod.example](../infra/.env.prod.example), templates [edge/](../infra/edge/), [backup-postgres.sh](../infra/backup-postgres.sh), [deploy-vps.ps1](../infra/deploy-vps.ps1) e [DEPLOY.md](processos/DEPLOY.md) para o padrão `edge-nginx` + sub-rede livre `10.214.17.0/24` (zero portas publicadas no host).
- Auditoria e suíte final:
  - Backend: `uv run ruff check .` limpo, `uv run pytest` (**12/12**) e `uvx pip-audit` (0 vulnerabilidades).
  - Frontend: `npm run build`, `npm test -- --watch=false` (**1/1**) e `npm audit --omit=dev` (0 vulnerabilidades).

### 2026-12-06 — Fase 4: Área Administrativa e Curadoria
- Implementada autenticação administrativa HMAC (`ADMIN_PASSWORD` + `SESSION_SECRET` do `.env`, cookie HttpOnly + Bearer token, rate limit por IP) em `backend/app/core/security.py`.
- Implementados endpoints protegidos em `backend/app/routers/admin.py` para curadoria de clubes/escudos, marcos históricos, recordes, partidas, mídias e disparo/logs de ingestão.
- Testes de segurança e curadoria em `backend/tests/test_admin.py`: `uv run ruff check .` limpo e `uv run pytest` com **12/12** testes passando.
- Adicionado botão **Curadoria / Admin** e painel completo no Angular (`frontend/src/app/components/admin-panel.component.ts`, `services/admin.service.ts`), com `npm run build` e `npm test -- --watch=false` (**1/1**) aprovados.

### 2026-12-06 — Fase 3: Wireframe Widescreen, Dashboards e Front-end Angular
- Aprovado wireframe widescreen com tema claro/escuro em [wireframe-dossie-futebol.html](design/wireframe-dossie-futebol.html).
- Adicionado filtro por `temporada` (ano) em `/api/clubes/{slug}` e novo endpoint `/api/clubes/{slug}/dashboard` no backend (`uv run ruff check .` limpo, `uv run pytest` **9/9**).
- Implementada interface pública completa no Angular (`frontend/src/app/app.ts`, `app.html`, `app.css`, `services/dossie.service.ts`) com filtro **Todos / Só Oficiais / Só Amistosos**, seletor de **Ano/Temporada**, aba **Dashboards**, painel lateral fixo **Detalhe em foco** (com embed seguro YouTube/ScoreBat) e todas as abas do dossiê.
- `npm run build` e `npm test -- --watch=false` (**1/1**) aprovados.
- Reservadas as portas livres `34100` (Frontend), `34200` (API) e `34432` (Postgres Docker) e registradas em `PORTAS_EM_USO.md`.

### 2026-12-06 — Fase 2: API Pública de Consultas e Estatísticas
- Criados schemas Pydantic em `backend/app/schemas/publico.py` e camada de serviço em `backend/app/services/dossie_service.py`.
- Implementados endpoints em `backend/app/routers/publico.py`: `/api/clubes/{slug}`, `/api/clubes/{slug}/partidas`, `/api/partidas/{id}`, `/api/clubes/{slug}/adversarios`, `/api/clubes/{slug}/conquistas`, `/api/clubes/{slug}/recordes`, `/api/clubes/{slug}/historia` e `/api/clubes/{slug}/jogadores`.
- `uv run ruff check .` sem erros e `uv run pytest` com **8/8** testes passando em banco isolado.

### 2026-12-06 — Fase 1: Modelo de Dados e Pipeline de Ingestão
- Configurado Alembic e aplicada migração inicial (`f01a0bba825f`) no PostgreSQL Docker (`dossie-futebol-db`).
- Implementados modelos SQLAlchemy centrados em clube (`clubes`, `clube_apelidos`, `competicoes`, `edicoes_competicao`, `estadios`, `partidas`, `jogadores`, `participacoes_partida`, `conquistas`, `recordes`, `marcos_historicos`, `midias`, `logs_ingestao`).
- Implementado seed do Palmeiras (incluindo apelido histórico `Palestra Itália` e vínculo `api_football=121`), importador histórico JSON (`backend/ingestao/importador_historico.py`), conector API-Football (`backend/ingestao/api_football.py`) e regra de proteção contra sobrescrita (`curado_manual=True`).
- Banco local populado com amostra inicial (`dados/palmeiras_amostra.json`: 3 partidas incluindo amistoso de 1915 + 2 conquistas).
- `uv run ruff check .` sem erros e `uv run pytest` com **5/5** testes passando em banco isolado.

### 2026-12-06 — Fase 0: Pacote Inicial e Base Executável
- Criados [AGENTS.md](../AGENTS.md), [README.md](../README.md), [.gitignore](../.gitignore), [.env.example](../.env.example) e [docker-compose.yml](../docker-compose.yml) com portas configuradas exclusivamente via `.env`.
- Container `dossie-futebol-db` (PostgreSQL 16) criado e validado.
- Backend FastAPI inicializado em `backend/` com endpoint `/api/health`, `ruff check .` e `pytest` (1/1) aprovados.
- Frontend Angular inicializado em `frontend/` com tema claro/escuro, proxy para `/api`, `ng build` e `ng test --watch=false` (2/2) aprovados.

### 2026-12-06 — Definição de Regras e Planejamento Inicial
- Criado e aprovado [REGRAS_PROJETO.md](REGRAS_PROJETO.md) (substituindo o modelo anterior `Regras_Alleart_Reels.md`).
- Definido nome provisório **Dossiê do Futebol**, foco inicial **por clubes** começando pelo **Palmeiras** (todas as competições + amistosos) e produção futura em **VPS Hostinger**.
- Pesquisadas opções de APIs e acervos (API-Football, TheSportsDB, ScoreBat Video API, YouTube Data API v3, RSSSF / datasets abertos).
- Criados [ARQUITETURA.md](ARQUITETURA.md) e [PLANO.md](PLANO.md).
