param(
    [string]$SshHost = "captacao-leads-vps",
    [string]$RemoteBase = "/opt/dossie-futebol"
)

$ErrorActionPreference = "Stop"

Write-Host "1/4 Conferindo conexão SSH (${SshHost})..."
ssh -o BatchMode=yes $SshHost "echo SSH_OK" | Out-Null

$listaPath = Join-Path $env:TEMP "dossie-futebol-files.txt"
$tarPath = Join-Path $env:TEMP "dossie-futebol.tar.gz"

$arquivos = git ls-files -co --exclude-standard backend frontend infra dados
[System.IO.File]::WriteAllText($listaPath, ($arquivos -join "`n") + "`n")

Write-Host "2/4 Empacotando código..."
tar -czf $tarPath -T $listaPath

Write-Host "3/4 Enviando para ${SshHost}:${RemoteBase}..."
scp $tarPath "${SshHost}:/tmp/dossie-futebol.tar.gz"

Write-Host "4/4 Extraindo e subindo containers na VPS..."
$remoteCmd = @"
set -e
mkdir -p ${RemoteBase}/codigo ${RemoteBase}/backup
rm -rf ${RemoteBase}/codigo.novo
mkdir -p ${RemoteBase}/codigo.novo
tar -xzf /tmp/dossie-futebol.tar.gz -C ${RemoteBase}/codigo.novo
rm -f /tmp/dossie-futebol.tar.gz
find ${RemoteBase}/codigo.novo/infra -type f \( -name '*.sh' -o -name '*.template' -o -name '*.yml' \) -exec sed -i 's/\r$//' {} +
rm -rf ${RemoteBase}/codigo.anterior
if [ -d ${RemoteBase}/codigo ]; then mv ${RemoteBase}/codigo ${RemoteBase}/codigo.anterior; fi
mv ${RemoteBase}/codigo.novo ${RemoteBase}/codigo
cd ${RemoteBase}/codigo
VPS_ENV_FILE=${RemoteBase}/.env docker compose --env-file ${RemoteBase}/.env -f infra/docker-compose.prod.yml up -d --build
"@

ssh $SshHost $remoteCmd
Remove-Item -Force $listaPath, $tarPath -ErrorAction SilentlyContinue
Write-Host "Deploy concluído na VPS ${SshHost}."
