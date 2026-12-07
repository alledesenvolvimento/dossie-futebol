import base64
import hashlib
import hmac
import json
import time
from collections import defaultdict

from fastapi import Header, HTTPException, Request

from app.core.config import settings

SESSION_TTL_SECONDS = 12 * 3600
MAX_LOGIN_ATTEMPTS = 10
WINDOW_SECONDS = 300

_tentativas_por_ip: dict[str, list[float]] = defaultdict(list)


def limpar_rate_limit_login() -> None:
    """Utilitário para isolar testes de rate limit."""
    _tentativas_por_ip.clear()


def verificar_rate_limit_login(ip: str) -> None:
    agora = time.time()
    recentes = [t for t in _tentativas_por_ip[ip] if agora - t < WINDOW_SECONDS]
    _tentativas_por_ip[ip] = recentes
    if len(recentes) >= MAX_LOGIN_ATTEMPTS:
        raise HTTPException(
            status_code=429,
            detail="Muitas tentativas de login. Aguarde alguns minutos.",
        )


def registrar_falha_login(ip: str) -> None:
    _tentativas_por_ip[ip].append(time.time())


def verificar_senha_admin(senha: str) -> bool:
    return hmac.compare_digest(senha.encode("utf-8"), settings.admin_password.encode("utf-8"))


def gerar_token_sessao() -> str:
    payload = json.dumps({"sub": "admin", "exp": int(time.time()) + SESSION_TTL_SECONDS})
    payload_b64 = base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii")
    assinatura = hmac.new(
        settings.session_secret.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload_b64}.{assinatura}"


def validar_token_sessao(token: str) -> bool:
    if "." not in token:
        return False
    payload_b64, assinatura = token.split(".", 1)
    esperada = hmac.new(
        settings.session_secret.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(assinatura, esperada):
        return False
    try:
        dados = json.loads(base64.urlsafe_b64decode(payload_b64.encode("ascii")).decode("utf-8"))
    except Exception:
        return False
    return dados.get("sub") == "admin" and int(dados.get("exp", 0)) > int(time.time())


def exigir_admin(
    request: Request,
    authorization: str | None = Header(default=None),
) -> str:
    """Dependência FastAPI que bloqueia acesso sem sessão administrativa válida."""
    token: str | None = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    elif "dossie_admin_token" in request.cookies:
        token = request.cookies.get("dossie_admin_token")

    if not token or not validar_token_sessao(token):
        raise HTTPException(status_code=401, detail="Autenticação administrativa obrigatória.")
    return "admin"
