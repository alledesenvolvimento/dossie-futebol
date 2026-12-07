# 📐 Regras de Construção do Projeto (Futebol)

> **Status: vigente, aprovado pelo Alle em 2026-12-06.**
> Adaptado a partir do modelo `Regras_Alleart_Reels.md` para o novo projeto de futebol e para o fluxo direto **Alle + Antigravity**. Este documento é **autocontido** (não depende de arquivos externos de outros projetos) e registra as regras de arquitetura, código, testes, ambiente e operação. O que ainda depende de decisão fica marcado com ❓.

---

## 🎯 1. O projeto

| Item | Valor |
|---|---|
| Nome | **Dossiê do Futebol** (provisório/referência, definido em 2026-12-06) |
| O que é | Portal e enciclopédia pública na web sobre futebol organizada inicialmente **por clubes** (começando pelo **Palmeiras**, cobrindo todas as competições e amistosos): resultados, conquistas/títulos, estatísticas, recordes e história |
| Quem usa | **Público geral** (leitura, busca, filtros e visualização sem login) + **Alle / Curadoria** (área administrativa protegida para ingestão, revisão e edição de dados históricos) |
| Pasta | `E:\Projetos\futebol\futebol` |
| Repositório | `https://github.com/alledesenvolvimento/dossie-futebol.git` (branch principal: `main`) |
| Backend | **Python + FastAPI** |
| Banco | **PostgreSQL no Docker Desktop**. Porta e credenciais vêm exclusivamente do `.env` |
| Front-end | **Angular**, na pasta `frontend/` do projeto |
| Visual do app | Estilo profissional de produto web/editorial, **com tema claro e escuro** (alternância na interface). Telas novas seguem wireframe aprovado antes da implementação |
| Produção | **VPS da Hostinger** (desenvolvimento local em `127.0.0.1`; procedimento de deploy será documentado em `docs/processos/DEPLOY.md`) |
| Autenticação | Leitura pública sem login; rotas administrativas e de curadoria protegidas por autenticação forte e controle de sessão |

---

## 👥 2. Papéis (Alle + Antigravity)

| Quem | Faz | Não faz |
|---|---|---|
| **Alle** | Define escopo, prioridades e regras de domínio (futebol); aprova arquitetura, wireframes e planos de fase; valida visualmente as telas; autoriza commits, pushes e deploys | — |
| **Antigravity** | Projeta arquitetura e plano de construção; implementa backend, front-end, pipelines de ingestão (ETL) e migrações; escreve e executa testes, linters e builds devolvendo as saídas reais; mantém a documentação de fase (`PLANO.md`, `ARQUITETURA.md`, `PROGRESSO.md`) | Não inventa decisões de produto em aberto; não expõe segredos do `.env` em docs, logs ou código; não faz `git push` nem deploy sem autorização explícita do Alle |

---

## 🗂️ 3. Dados, Ingestão e Curadoria (Fluxo Híbrido)

O projeto combina **ingestão automática** (APIs, datasets e scripts) com **curadoria manual** (história, contexto de recordes, correções e validação de títulos).

1. **Separação de camadas de dados:**
   - Scripts de coleta/importação ficam isolados em módulo próprio no backend (ex.: `backend/ingestao/`).
   - Pipelines de ingestão devem ser **idempotentes** (rodar duas vezes não duplica partidas, gols ou títulos) e registrar **origem e data da coleta**.
2. **Proteção contra sobrescrita (regra de ouro):**
   - Dados revisados ou escritos manualmente pela curadoria (textos históricos, observações de recordes, correções manuais) **nunca podem ser sobrescritos silenciosamente** por uma re-importação automática.
3. **Normalização de entidades:**
   - Clubes, competições, estádios e jogadores devem ter identificadores canônicos e mapeamento de nomes/apelidos alternativos vindos de fontes externas, evitando duplicidades.
4. **Arquivos grandes fora do Git:**
   - Dumps de banco, caches de scraping, CSVs/JSONs brutos muito grandes e mídias temporárias ficam fora do versionamento (`.gitignore`). Apenas seeds essenciais e esquemas vão para o repositório.

---

## 🧪 4. Testes, Segurança e Qualidade

Como será um **portal público na web**, a confiabilidade dos cálculos (estatísticas/recordes) e a segurança das rotas administrativas são obrigatórias:

1. **Verificação estática:** `ruff` (formatação e lint no Python) e lint/typecheck do Angular no front-end.
2. **Testes unitários:** obrigatórios para todas as regras de negócio críticas:
   - Cálculo de tabelas, classificações, critérios de desempate e estatísticas agregadas;
   - Detecção e validação de recordes;
   - Parsers, normalização de entidades e proteção contra sobrescrita na ingestão.
3. **Testes de integração:**
   - Rotas da API + PostgreSQL em **banco de teste isolado** (nunca rodar suíte de testes sobre o banco de desenvolvimento ou produção).
4. **Segurança:**
   - `pip-audit` e `npm audit` periódicos;
   - Testes garantindo que rotas administrativas/escrita exigem autenticação e que leitura pública não vaza dados internos;
   - Proteção contra path traversal (caso sirva arquivos/imagens locais), validação estrita de entrada (Pydantic) e rate limiting em produção.
5. **Build e fumaça (smoke test):**
   - Build de produção do Angular e subida limpa da API validados ao fim de cada fatia que altera interface ou rotas;
   - Conferência visual no navegador para telas novas.
6. **Integridade dos testes:**
   - Testes existentes **não devem ser editados ou relaxados** para "fazer passar" uma mudança. Se um teste antigo quebrar, investigar a causa real e alinhar antes de alterar o contrato.

---

## 🪜 5. Fluxo de Desenvolvimento

1. **Antes do código (Pacote inicial e Arquitetura):**
   - Fechar as pendências da Seção 8;
   - Definir o modelo de dados (`docs/ARQUITETURA.md`) e o plano de fases (`docs/PLANO.md`).
2. **Ciclo por fatia/etapa:**
   - Alinhamento do escopo da fatia → Implementação → Lint, testes e build → Validação pelo Alle → Commit organizado → Push no fechamento da fase (ou quando autorizado).
3. **Wireframe antes de telas novas:**
   - Toda nova tela ou fluxo visual relevante passa por aprovação de wireframe/layout (respeitando tema claro e escuro) antes da codificação final no Angular.
4. **Rascunho de fases (a detalhar no `PLANO.md`):**
   - **Fase 0 — Base:** estrutura de pastas, Docker Compose com Postgres, FastAPI "hello", Angular inicial, `.env.example`, `.gitignore`, `AGENTS.md`.
   - **Fase 1 — Modelo de Dados & Ingestão:** esquema relacional (competições, edições, times, jogos, títulos, jogadores, recordes, história), migrações (Alembic) e primeiro pipeline de carga + proteção de curadoria.
   - **Fase 2 — API de Consulta:** endpoints públicos de busca, filtros, estatísticas, rankings, recordes e páginas históricas.
   - **Fase 3 — Front-end Público:** telas principais (Home, Competições, Clubes/Seleções, Partidas/Resultados, Recordes e História) em tema claro e escuro.
   - **Fase 4 — Curadoria & Admin:** autenticação e telas protegidas para revisão, edição histórica e disparo/acompanhamento de ingestão.
   - **Fase 5 — Operação & Deploy:** hardening, cache/performance, backup de banco e publicação em produção.

---

## 🖥️ 6. Ambiente e Convenções

- **Sistema:** Windows 11 + PowerShell. Banco PostgreSQL no Docker Desktop; backend e front-end rodando direto no Windows durante o desenvolvimento.
- **Rede local:** usar `127.0.0.1` (evitar `localhost` em configurações de API/proxy para prevenir problemas de resolução IPv4/IPv6).
- **Portas:** **nenhum número de porta fixo** em código, documentação ou `docker-compose.yml` — todas as portas configuráveis vêm exclusivamente do `.env` (documentado no `.env.example`).
- **Segredos:** `.env` nunca vai para o Git e nunca é lido/copiado para documentação.

### 🧹 6.1 Raiz limpa

- Na raiz do repositório ficam apenas as pastas previstas (`backend/`, `frontend/`, `docs/`, `infra/`, e `dados/` se houver seeds versionados) e os arquivos essenciais (`AGENTS.md`, `README.md`, `.gitignore`, `.env.example`, `docker-compose.yml`).
- **Nada solto na raiz:** scripts auxiliares ficam em `backend/` ou `infra/`; documentação nova vai para `docs/` na subpasta adequada.

### 💸 6.2 Eficiência e clareza

- Usar geradores oficiais de estrutura (`ng generate`, `alembic revision`, etc.) antes de escrever boilerplate manual.
- Manter os documentos de acompanhamento (`PROGRESSO.md`, `PLANO.md`, `ARQUITETURA.md`) objetivos e atualizados a cada fase concluída.

---

## 📦 7. Pacote Inicial de Documentação (Próximo Passo)

Após aprovar estas regras e remover `Regras_Alleart_Reels.md`, o pacote inicial a ser criado antes da Fase 0 inclui:
- `AGENTS.md` (instruções operacionais rápidas para agentes no repositório)
- `README.md`, `.gitignore`, `.env.example`, `docker-compose.yml`
- `docs/ARQUITETURA.md` (modelo de dados, módulos e fluxo de ingestão/curadoria)
- `docs/PLANO.md` (fases detalhadas e critérios de pronto)
- `docs/PROGRESSO.md` (registro vivo do andamento)

---

## ✅ 8. Decisões fechadas e pendências

1. ✅ **Nome do projeto:** **Dossiê do Futebol** (`https://github.com/alledesenvolvimento/dossie-futebol.git`).
2. ✅ **Recorte inicial (MVP):** **por clubes**, começando pelo **Palmeiras**, cobrindo tudo o que o clube participa (competições oficiais e amistosos).
3. ✅ **Fontes de dados:** serão pesquisadas e definidas pelo Antigravity (APIs, datasets e fontes históricas confiáveis), combinando ingestão automática + curadoria manual.
4. ✅ **Produção:** **VPS da Hostinger** (2026-12-06).
