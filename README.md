# ⚽ Dossiê do Futebol

Portal e enciclopédia pública sobre futebol organizada por **clubes** (iniciando pelo **Palmeiras**, cobrindo competições oficiais e amistosos): resultados, conquistas, estatísticas, recordes e história.

## Stack
- **Backend:** Python + FastAPI (`backend/`)
- **Banco de Dados:** PostgreSQL 16 via Docker Compose (`docker-compose.yml`)
- **Front-end:** Angular (`frontend/`)

## Documentação
- [Regras do Projeto](docs/REGRAS_PROJETO.md)
- [Arquitetura](docs/ARQUITETURA.md)
- [Plano de Construção](docs/PLANO.md)
- [Progresso](docs/PROGRESSO.md)

## Como Rodar Localmente (Windows / PowerShell)
1. Copie `.env.example` para `.env` e preencha as variáveis e portas livres da sua máquina.
2. Suba o banco de dados:
   ```powershell
   docker compose up -d db
   ```
3. Inicie o backend (na pasta `backend/`):
   ```powershell
   uv sync
   uv run uvicorn app.main:app --host 127.0.0.1 --port $env:API_PORT --reload
   ```
4. Inicie o frontend (na pasta `frontend/`):
   ```powershell
   npm install
   npm start
   ```
