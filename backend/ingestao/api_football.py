from datetime import datetime

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from ingestao.persistencia import (
    ResumoIngestao,
    registrar_log_ingestao,
    resolver_ou_criar_clube,
    resolver_ou_criar_edicao,
    resolver_ou_criar_estadio,
    upsert_partida,
)
from ingestao.seed_palmeiras import garantir_seed_palmeiras

API_FOOTBALL_BASE_URL = "https://v3.football.api-sports.io"
PALMEIRAS_API_FOOTBALL_ID = 121


def _classificar_competicao(league: dict) -> tuple[str, str, bool]:
    nome = (league.get("name") or "").lower()
    tipo = (league.get("type") or "").lower()
    if "friendl" in nome or "amist" in nome:
        return "amistoso", "amistoso", False
    if "libertadores" in nome or "copa america" in nome or "club world" in nome:
        return "copa", "continental", True
    if "paulista" in nome:
        return "estadual", "estadual", True
    if tipo == "cup":
        return "copa", "nacional", True
    return "liga", "nacional", True


def _mapear_status(short_status: str | None) -> str:
    if short_status in {"FT", "AET", "PEN"}:
        return "finalizada"
    if short_status in {"CANC", "PST", "ABD"}:
        return "cancelada"
    return "agendada"


def processar_fixtures_api_football(
    db: Session,
    fixtures: list[dict],
    fonte_origem: str = "api_football",
) -> ResumoIngestao:
    """Processa lista de fixtures no formato da API-Football v3 de forma idempotente."""
    garantir_seed_palmeiras(db)
    resumo = ResumoIngestao()

    for item in fixtures:
        fixture = item["fixture"]
        league = item["league"]
        teams = item["teams"]
        goals = item["goals"]
        score = item.get("score", {})
        penalty = score.get("penalty", {})

        categoria, ambito, oficial = _classificar_competicao(league)
        edicao = resolver_ou_criar_edicao(
            db,
            nome_competicao=league["name"],
            temporada=str(league["season"]),
            categoria=categoria,
            ambito=ambito,
            oficial=oficial,
        )

        mandante = resolver_ou_criar_clube(
            db,
            teams["home"]["name"],
            fonte=fonte_origem,
            codigo_externo=str(teams["home"]["id"]),
            escudo_url=teams["home"].get("logo"),
        )
        visitante = resolver_ou_criar_clube(
            db,
            teams["away"]["name"],
            fonte=fonte_origem,
            codigo_externo=str(teams["away"]["id"]),
            escudo_url=teams["away"].get("logo"),
        )

        venue = fixture.get("venue") or {}
        estadio = resolver_ou_criar_estadio(
            db,
            venue.get("name"),
            cidade=venue.get("city"),
        )

        dt = datetime.fromisoformat(fixture["date"].replace("Z", "+00:00"))
        status_short = (fixture.get("status") or {}).get("short")

        resultado = upsert_partida(
            db,
            edicao_id=edicao.id,
            data_partida=dt.date(),
            hora_partida=dt.time().replace(tzinfo=None),
            estadio_id=estadio.id if estadio else None,
            mandante_id=mandante.id,
            visitante_id=visitante.id,
            gols_mandante=goals.get("home"),
            gols_visitante=goals.get("away"),
            penaltis_mandante=penalty.get("home"),
            penaltis_visitante=penalty.get("away"),
            status=_mapear_status(status_short),
            fonte_origem=fonte_origem,
            fonte_id_externo=str(fixture["id"]),
        )
        resumo.somar(resultado)

    registrar_log_ingestao(
        db,
        fonte=fonte_origem,
        status="sucesso",
        resumo=resumo,
        detalhes=f"Fixtures processados: {len(fixtures)}",
    )
    db.commit()
    return resumo


def sincronizar_temporada_api_football(
    db: Session,
    *,
    temporada: int,
    team_id: int = PALMEIRAS_API_FOOTBALL_ID,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Consulta a API-Football para um time e temporada e persiste no banco."""
    if not settings.api_football_key:
        raise RuntimeError("API_FOOTBALL_KEY não configurada no .env.")

    headers = {"x-apisports-key": settings.api_football_key}
    params = {"team": team_id, "season": temporada}

    if client is not None:
        resp = client.get(f"{API_FOOTBALL_BASE_URL}/fixtures", headers=headers, params=params)
        resp.raise_for_status()
        fixtures = resp.json().get("response", [])
    else:
        with httpx.Client(timeout=30.0) as http:
            resp = http.get(f"{API_FOOTBALL_BASE_URL}/fixtures", headers=headers, params=params)
            resp.raise_for_status()
            fixtures = resp.json().get("response", [])

    return processar_fixtures_api_football(db, fixtures)
