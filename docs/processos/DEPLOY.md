# 🚀 Deploy em Produção — Dossiê do Futebol (`captacao-leads-vps`)

Guia completo e **autocontido** para publicar, atualizar, fazer backup e reverter o **Dossiê do Futebol** na VPS Hostinger (`captacao-leads-vps`), sem depender de documentação de outros repositórios.

> **Regra de segurança:** nunca gravar IP, senha, token ou chave privada no repositório. O alias SSH `captacao-leads-vps` fica apenas no `C:\Users\<usuario>\.ssh\config` do seu PC, e os segredos de produção ficam exclusivamente em `/opt/dossie-futebol/.env` (permissão `600`) na VPS.

---

## 🧭 1. Arquitetura na VPS

```text
Navegador ──HTTPS──> edge-nginx (/opt/edge, portas 80 e 443)
                        ▼ rede externa: edge (172.18.0.0/16)
                     dossie-prod-web (Nginx + Angular + proxy /api/)
                        ▼ rede interna: dossie-prod_internal (10.214.17.0/24)
                     dossie-prod-api (FastAPI + Alembic)
                     dossie-prod-postgres (PostgreSQL 16)
```

- **Nenhuma porta de serviço do projeto é publicada no host.** Apenas o `edge-nginx` publica `80` e `443`.
- **Pastas na VPS:**
  - `/opt/dossie-futebol/.env` — domínio, sub-rede, portas internas e segredos (`chmod 600`);
  - `/opt/dossie-futebol/codigo` — código do deploy atual;
  - `/opt/dossie-futebol/codigo.anterior` — código do deploy anterior (para rollback);
  - `/opt/dossie-futebol/backup` — dumps compactados do PostgreSQL (`chmod 700`);
  - `/opt/edge/conf.d/` — blocos Nginx da borda e `/opt/edge/backup/` (backups automáticos da borda).

---

## 🔍 2. Reconhecimento Prévio (Somente Leitura)

Antes do primeiro deploy, confira a saúde da VPS e confirme que a sub-rede `10.214.17.0/24` continua livre:

```powershell
ssh -o BatchMode=yes captacao-leads-vps "echo SSH_OK"
ssh captacao-leads-vps "docker ps -a --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'"
ssh captacao-leads-vps "docker network ls -q | xargs docker network inspect --format '{{.Name}} {{range .IPAM.Config}}{{.Subnet}} {{end}}'"
```

---

## 🆕 3. Primeiro Deploy (Do Zero ao HTTPS)

### 3.1 Criar o `.env` na VPS
1. Crie a estrutura na VPS:
   ```powershell
   ssh captacao-leads-vps "mkdir -p /opt/dossie-futebol/backup && chmod 700 /opt/dossie-futebol/backup"
   ```
2. Copie [infra/.env.prod.example](../../infra/.env.prod.example) para `/opt/dossie-futebol/.env` na VPS:
   ```powershell
   scp infra/.env.prod.example captacao-leads-vps:/opt/dossie-futebol/.env
   ssh captacao-leads-vps "chmod 600 /opt/dossie-futebol/.env"
   ```
3. Edite `/opt/dossie-futebol/.env` direto na VPS (`nano /opt/dossie-futebol/.env`) preenchendo:
   - `PROJETO_DOMINIO=` seu domínio/subdomínio público;
   - `REDE_INTERNA_CIDR=10.214.17.0/24`;
   - `API_PORT=` porta interna da API (ex.: `8000`, não publicada no host);
   - `WEB_PORTA_INTERNA=` porta interna do Nginx do `web` (ex.: `8080`, não publicada no host);
   - `POSTGRES_PASSWORD=`, `ADMIN_PASSWORD=` e `SESSION_SECRET=` (gere segredos fortes na VPS com `openssl rand -hex 32`).

### 3.2 Subir o código e os containers do projeto
Na raiz do repositório no Windows PowerShell (somente quando autorizado):
```powershell
.\infra\deploy-vps.ps1
```
Isso empacota `backend/`, `frontend/`, `infra/` e `dados/`, envia para `/opt/dossie-futebol/codigo`, aplica as migrações Alembic automaticamente e sobe `dossie-prod-postgres`, `dossie-prod-api` e `dossie-prod-web`.

### 3.3 Registrar o projeto na borda (`/opt/edge`) e emitir SSL
1. Copie os templates de borda para `/opt/edge/conf.d/`:
   ```powershell
   ssh captacao-leads-vps "cp /opt/dossie-futebol/codigo/infra/edge/dossie-futebol.*.conf.template /opt/edge/conf.d/"
   ```
2. No `/opt/edge/.env` na VPS, adicione as variáveis do projeto (usadas pelos scripts da borda):
   - `DOSSIE_FUTEBOL_DOMINIO=<SEU_DOMINIO>`
   - `DOSSIE_FUTEBOL_WEB_CONTAINER=dossie-prod-web`
   - `DOSSIE_FUTEBOL_WEB_PORTA=<MESMA_WEB_PORTA_INTERNA>`
3. Garanta que o DNS (`registro A` ou `CNAME`) aponta para o IP da VPS e confira:
   ```powershell
   nslookup <SEU_DOMINIO>
   ```
4. Ative primeiro o modo HTTP (apenas desafio ACME do Let's Encrypt):
   ```powershell
   ssh -t captacao-leads-vps "bash /opt/edge/scripts/instalar-projeto.sh dossie-futebol http"
   ```
5. Emita o certificado SSL:
   ```powershell
   ssh -t captacao-leads-vps "bash /opt/edge/scripts/emitir-certificado.sh <SEU_DOMINIO>"
   ```
6. Ative o bloco HTTPS definitivo:
   ```powershell
   ssh -t captacao-leads-vps "bash /opt/edge/scripts/instalar-projeto.sh dossie-futebol ssl"
   ```

### 3.4 Carga inicial de dados no banco de produção
```powershell
ssh captacao-leads-vps "docker exec dossie-prod-api uv run python -m ingestao.cli importar-historico ../dados/palmeiras_amostra.json"
```
Opcionalmente, rode também `wikimedia` para buscar escudos faltantes:
```powershell
ssh captacao-leads-vps "docker exec dossie-prod-api uv run python -m ingestao.cli wikimedia"
```

---

## 🔄 4. Atualização Contínua

A cada nova entrega (somente quando autorizado pelo Alle):
```powershell
.\infra\deploy-vps.ps1
```
O script preserva `/opt/dossie-futebol/.env` e `/opt/dossie-futebol/backup/`, guarda a versão anterior em `/opt/dossie-futebol/codigo.anterior` e reconstrói os containers.

---

## 💾 5. Backup Automático do PostgreSQL

O script [infra/backup-postgres.sh](../../infra/backup-postgres.sh) gera dumps compactados (`.sql.gz`, `chmod 600`) em `/opt/dossie-futebol/backup/` e remove arquivos com mais de 14 dias.

Agende no `crontab -e` da VPS (diariamente às 03:30):
```cron
30 3 * * * /opt/dossie-futebol/codigo/infra/backup-postgres.sh >> /var/log/dossie-backup.log 2>&1
```

Para testar um backup manual a qualquer momento:
```powershell
ssh captacao-leads-vps "bash /opt/dossie-futebol/codigo/infra/backup-postgres.sh"
```

---

## ⏪ 6. Rollback Rápido

Se uma atualização apresentar problema:
- **Reverter código e containers:**
  ```powershell
  ssh captacao-leads-vps "cd /opt/dossie-futebol && rm -rf codigo.falho && mv codigo codigo.falho && mv codigo.anterior codigo && cd codigo && VPS_ENV_FILE=/opt/dossie-futebol/.env docker compose --env-file /opt/dossie-futebol/.env -f infra/docker-compose.prod.yml up -d --build"
  ```
- **Reverter configuração da borda:** restaure o `.conf` anterior de `/opt/edge/backup/` para `/opt/edge/conf.d/dossie-futebol.conf`, valide com `docker exec edge-nginx nginx -t` e recarregue com `docker exec edge-nginx nginx -s reload`.

---

## ✅ 7. Smoke Test Pós-Deploy

Execute no PowerShell do seu PC após subir ou atualizar:

```powershell
curl.exe -sS "https://<SEU_DOMINIO>/api/health"
```
Esperado: `{"status":"ok","database":"ok","project":"Dossiê do Futebol","environment":"production"}`.

```powershell
curl.exe -sS -o NUL -w "%{http_code}" "https://<SEU_DOMINIO>/api/admin/me"
```
Esperado: `401`.

```powershell
curl.exe -sS -o NUL -w "%{http_code} %{redirect_url}" -I "http://<SEU_DOMINIO>/"
```
Esperado: `301` redirecionando para `https://<SEU_DOMINIO>/`.

Por fim, abra `https://<SEU_DOMINIO>/` no navegador e valide KPIs, gráficos, filtros e o painel **Curadoria / Admin**.
