# AGENTS.md — Dossiê do Futebol

Instruções operacionais para agentes trabalhando neste repositório.

## Regras Principais
- **Fonte da verdade:** [docs/REGRAS_PROJETO.md](docs/REGRAS_PROJETO.md), [docs/ARQUITETURA.md](docs/ARQUITETURA.md) e [docs/PLANO.md](docs/PLANO.md).
- **Raiz limpa:** apenas `backend/`, `frontend/`, `docs/`, `infra/`, `dados/` (quando houver) e os arquivos essenciais (`AGENTS.md`, `README.md`, `.gitignore`, `.env.example`, `docker-compose.yml`). Nada solto na raiz.
- **Portas e segredos:** nunca fixar portas em código, docs ou `docker-compose.yml`; tudo vem do `.env`. Nunca ler ou copiar segredos do `.env` para docs/commits. Usar `127.0.0.1` localmente.
- **Proteção de dados curados:** scripts em `backend/ingestao/` **nunca** sobrescrevem registros com `curado_manual = true`.
- **Testes:** nunca rodar testes contra o banco de desenvolvimento/produção; usar banco de teste isolado. Nunca relaxar testes existentes para fazer passar.
- **Git:** nunca fazer `git push` ou deploy sem autorização explícita do Alle.

## Comandos Úteis (Windows / PowerShell)
- Subir Postgres: `docker compose up -d db`
- Backend lint e testes: `cd backend; uv run ruff check .; uv run pytest`
- Frontend build e testes: `cd frontend; npm run build; npm test -- --watch=false`
