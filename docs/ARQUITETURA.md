# 🏗️ Arquitetura — Dossiê do Futebol

> **Status:** Versão inicial (2026-12-06), alinhada ao [REGRAS_PROJETO.md](REGRAS_PROJETO.md).
> **Recorte MVP:** Portal centrado em **Clubes**, iniciando pelo **Palmeiras** (todas as competições oficiais + amistosos), com estrutura multi-clube pronta para expansão.

---

## 1. Visão Geral e Stack

```text
[Browser Público / Admin]
        │  HTTPS (Nginx na VPS Hostinger)
        ▼
[Front-end: Angular]  (tema claro/escuro, SSR/SPA estática em produção)
        │  /api/*
        ▼
[Backend: Python + FastAPI]  (escutando em 127.0.0.1:$API_PORT)
   ├── API Pública (leitura: dossiê, jogos, títulos, stats, recordes, história)
   ├── API Admin (protegida: curadoria, revisão histórica, disparo de ingestão)
   └── Módulo de Ingestão (`backend/ingestao/`)
        ├── Conectores de API (API-Football, TheSportsDB, ScoreBat, YouTube)
        └── Parsers Históricos (RSSSF / datasets abertos / CSV-JSON)
        │
        ▼
[PostgreSQL 16 (Docker Desktop local / Docker na VPS)]
```

---

## 2. Modelo de Dados (Centrado em Clube)

O núcleo do banco é relacional e **agnóstico de clube** (o Palmeiras é o primeiro registro principal, mas qualquer clube futuro usa exatamente as mesmas tabelas):

### 2.1 Entidades Principais
- **`clubes`**: `id`, `slug` (`palmeiras`), `nome`, `nome_curto`, `sigla`, `pais`, `cidade`, `fundacao_data`, `estadio_principal_id`, `escudo_url`, `resumo_historia`, `ativo_no_portal`.
- **`clube_apelidos` / `mapeamento_externo`**: mapeia nomes históricos (ex.: *Palestra Itália*) e IDs de APIs externas (`api_football_id`, `thesportsdb_id`) para evitar duplicidade.
- **`competicoes`**: `id`, `slug`, `nome`, `categoria` (`liga`, `copa`, `estadual`, `internacional`, `amistoso`, `torneio_amistoso`), `ambito` (`estadual`, `nacional`, `continental`, `mundial`, `amistoso`), `oficial` (bool).
- **`edicoes_competicao`**: `id`, `competicao_id`, `temporada` (ex.: `1999`, `2024`), `nome_exibicao`, `regulamento_resumo`.
- **`estadios`**: `id`, `nome`, `cidade`, `pais`, `capacidade`, `foto_url`.
- **`partidas`**:
  - `id`, `edicao_id`, `data_hora` (ou `data` + `hora_desconhecida` para jogos antigos), `estadio_id`, `publico`, `status` (`finalizada`, `agendada`, `cancelada`, `wo`).
  - `mandante_id`, `visitante_id`, `gols_mandante`, `gols_visitante`, `penaltis_mandante`, `penaltis_visitante`.
  - `observacoes_curadas` (texto editorial), `curado_manual` (bool), `fonte_origem`, `fonte_id_externo`, `atualizado_em`.
- **`jogadores`**: `id`, `slug`, `nome`, `nome_completo`, `data_nascimento`, `nacionalidade`, `posicao`, `foto_url`, `biografia_curada`.
- **`participacoes_partida`** (súmula/eventos quando disponíveis): `partida_id`, `jogador_id`, `clube_id`, `titular`, `minutos_jogados`, `gols`, `assistencias`, `cartoes_amarelos`, `cartao_vermelho`.
- **`conquistas` (títulos)**: `id`, `clube_id`, `competicao_id`, `edicao_id`, `ano`, `titulo_exibicao`, `invicto` (bool), `artilheiro_texto`, `tecnico_nome`, `resumo_curado`, `curado_manual` (bool).
- **`recordes`**: `id`, `clube_id`, `categoria` (`sequencia`, `goleada`, `artilharia`, `publico`, `jogos`, `titulo`), `titulo`, `valor_destaque`, `descricao`, `partida_relacionada_id`, `jogador_relacionado_id`, `curado_manual` (bool).
- **`marcos_historicos`**: `id`, `clube_id`, `ano`, `data_exata`, `titulo`, `narrativa_markdown`, `imagem_url`, `ordem`.
- **`midias`**: `id`, `entidade_tipo` (`partida`, `jogador`, `clube`, `marco`), `entidade_id`, `tipo` (`video_gol`, `melhores_momentos`, `foto`, `escudo`), `provedor` (`youtube`, `scorebat`, `thesportsdb`, `api_football`, `acervo`), `url_ou_embed`, `titulo`, `curado_manual` (bool).

### 2.2 Regra de Proteção contra Sobrescrita
- Todo registro editado pelo painel Admin recebe `curado_manual = true` (ou campos curados separados dos campos brutos).
- Os scripts de `backend/ingestao/` **nunca sobrescrevem** registros ou campos marcados como `curado_manual = true`. No máximo gravam alertas em log de divergência para revisão humana.

---

## 3. Estratégia de Fontes de Dados e Mídia

| Tipo de dado | Fonte principal | Uso no Dossiê |
|---|---|---|
| **Jogos recentes e atuais** | **API-Football (v3)** | Placar, calendário, campeonatos atuais e amistosos recentes de clubes |
| **Histórico antigo (1914 em diante)** | **RSSSF Brasil / datasets abertos (`openfootball`, etc.) + parsers** | Carga inicial de campanhas, estaduais, amistosos antigos e confrontos |
| **Escudos, fotos e estádios** | **TheSportsDB + API-Football** | PNGs de escudos, fotos de jogadores atuais, imagens de estádios |
| **Vídeos de gols e lances** | **ScoreBat Video API + YouTube Data API v3** | Embeds oficiais autorizados (TV do clube / ligas); **nunca** hospedamos arquivos de vídeo protegidos na VPS |
| **História, recordes e súmulas antigas** | **Curadoria manual (Admin)** | Textos históricos, contexto de títulos, recordes validados |

---

## 4. Organização de Pastas (Raiz Limpa)

```text
E:\Projetos\futebol\futebol\
├── AGENTS.md
├── README.md
├── .gitignore
├── .env.example
├── docker-compose.yml
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/          # config (.env), segurança/auth, banco
│   │   ├── models/        # SQLAlchemy + Alembic
│   │   ├── schemas/       # Pydantic
│   │   ├── services/      # cálculos de estatísticas, recordes, consultas
│   │   └── routers/       # rotas públicas e admin
│   ├── ingestao/          # conectores API, parsers históricos, CLI de carga
│   └── tests/             # unitários, integração (banco de teste) e segurança
├── frontend/              # Angular (tema claro/escuro)
├── docs/
│   ├── REGRAS_PROJETO.md
│   ├── ARQUITETURA.md
│   ├── PLANO.md
│   ├── PROGRESSO.md
│   ├── design/            # wireframes HTML/PNG
│   └── processos/         # DEPLOY.md (Hostinger VPS)
└── infra/                 # scripts de deploy, nginx config
```

---

## 5. Segurança e Produção (VPS Hostinger)

- **Leitura pública:** endpoints `GET` abertos, sem necessidade de conta, com paginação obrigatória e cache de consultas pesadas (estatísticas históricas).
- **Área Admin:** login dedicado com senha/hash seguro, token/sessão com expiração, proteção contra brute-force e bloqueio total de escrita para usuários anônimos.
- **Deploy:** VPS Hostinger com Nginx atuando como proxy reverso (`/api/` → FastAPI em `127.0.0.1`), HTTPS via Let's Encrypt e PostgreSQL em volume persistente com rotina de backup.
