import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entidades import Clube
from ingestao.persistencia import ResumoIngestao, registrar_log_ingestao

THESPORTSDB_BASE_URL = "https://www.thesportsdb.com/api/v1/json"


def _escolher_time_futebol(teams: list[dict] | None, nome_busca: str) -> dict | None:
    if not teams:
        return None
    futebol = [t for t in teams if (t.get("strSport") or "").lower() == "soccer"]
    if not futebol:
        return None
    alvo = nome_busca.lower()
    for t in futebol:
        if (t.get("strTeam") or "").lower() == alvo:
            return t
    return futebol[0]


def buscar_escudo_thesportsdb(
    nome_clube: str,
    *,
    client: httpx.Client,
    api_key: str,
) -> str | None:
    """Consulta TheSportsDB v1 pelo nome do clube e retorna a URL do escudo (strBadge)."""
    resp = client.get(
        f"{THESPORTSDB_BASE_URL}/{api_key}/searchteams.php",
        params={"t": nome_clube},
    )
    if resp.status_code in {403, 404, 429}:
        return None
    resp.raise_for_status()
    teams = resp.json().get("teams")
    escolhido = _escolher_time_futebol(teams, nome_clube)
    if not escolhido:
        return None
    return escolhido.get("strBadge") or escolhido.get("strTeamBadge")


def enriquecer_escudos_thesportsdb(
    db: Session,
    *,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Preenche escudo_url de clubes que ainda não possuem logo, sem sobrescrever existentes."""
    api_key = settings.thesportsdb_key.strip() or "3"
    clubes = db.scalars(select(Clube).where(Clube.escudo_url.is_(None))).all()
    resumo = ResumoIngestao()

    def _processar(http: httpx.Client) -> None:
        for clube in clubes:
            badge = buscar_escudo_thesportsdb(clube.nome_curto, client=http, api_key=api_key)
            if not badge and clube.nome != clube.nome_curto:
                badge = buscar_escudo_thesportsdb(clube.nome, client=http, api_key=api_key)
            if badge:
                clube.escudo_url = badge
                resumo.atualizados += 1

    if client is not None:
        _processar(client)
    else:
        with httpx.Client(timeout=20.0) as http:
            _processar(http)

    registrar_log_ingestao(
        db,
        fonte="thesportsdb",
        status="sucesso",
        resumo=resumo,
        detalhes=f"Clubes sem escudo verificados: {len(clubes)}",
    )
    db.commit()
    return resumo
