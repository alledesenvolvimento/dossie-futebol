from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import limpar_rate_limit_login
from app.main import app
from app.models.entidades import Clube, Partida
from ingestao.importador_historico import importar_arquivo_historico


@pytest.fixture()
def admin_client_e_db() -> tuple[TestClient, Session]:
    limpar_rate_limit_login()
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_local = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = session_local()

    amostra = Path(__file__).resolve().parents[2] / "dados" / "palmeiras_amostra.json"
    importar_arquivo_historico(session, amostra)

    def override_get_db():
        try:
            yield session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app), session
    finally:
        app.dependency_overrides.clear()
        session.close()


def test_rotas_admin_bloqueadas_sem_autenticacao(
    admin_client_e_db: tuple[TestClient, Session],
) -> None:
    client, _ = admin_client_e_db

    assert client.get("/api/admin/me").status_code == 401
    assert client.get("/api/admin/clubes").status_code == 401
    assert client.post("/api/admin/clubes/palmeiras/recordes", json={}).status_code == 401
    assert client.post("/api/admin/ingestao/wikimedia").status_code == 401
    assert client.post("/api/admin/ingestao/verdazzo", json={}).status_code == 401
    assert client.post("/api/admin/ingestao/videos").status_code == 401


def test_login_e_curadoria_completa(
    admin_client_e_db: tuple[TestClient, Session],
) -> None:
    client, session = admin_client_e_db

    resp_errado = client.post("/api/admin/login", json={"senha": "senha-errada-qualquer"})
    assert resp_errado.status_code == 401

    resp_ok = client.post("/api/admin/login", json={"senha": settings.admin_password})
    assert resp_ok.status_code == 200
    token = resp_ok.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert client.get("/api/admin/me", headers=headers).status_code == 200

    palmeiras = session.scalar(select(Clube).where(Clube.slug == "palmeiras"))
    partida = session.scalar(select(Partida))
    assert palmeiras is not None and partida is not None

    upd = client.patch(
        f"/api/admin/clubes/{palmeiras.id}",
        headers=headers,
        json={"escudo_url": "https://cdn.local/palmeiras-hd.svg"},
    )
    assert upd.status_code == 200
    assert upd.json()["curado_manual"] is True
    assert upd.json()["escudo_url"] == "https://cdn.local/palmeiras-hd.svg"

    marco = client.post(
        "/api/admin/clubes/palmeiras/marcos",
        headers=headers,
        json={
            "ano": 1942,
            "titulo": "Arrancada Heroica",
            "narrativa_markdown": "Primeiro título como Palmeiras.",
        },
    )
    assert marco.status_code == 201
    marco_id = marco.json()["id"]

    rec = client.post(
        "/api/admin/clubes/palmeiras/recordes",
        headers=headers,
        json={
            "categoria": "titulo",
            "titulo": "Maior campeão brasileiro",
            "valor_destaque": "12 títulos",
        },
    )
    assert rec.status_code == 201
    rec_id = rec.json()["id"]

    midia = client.post(
        f"/api/admin/partidas/{partida.id}/midias",
        headers=headers,
        json={
            "tipo": "melhores_momentos",
            "provedor": "youtube",
            "url_ou_embed": "https://www.youtube.com/embed/abc123",
            "titulo": "Gols da partida",
        },
    )
    assert midia.status_code == 201
    midia_id = midia.json()["id"]

    # Verifica que os dados curados aparecem na API pública
    assert len(client.get("/api/clubes/palmeiras/historia").json()) == 1
    assert len(client.get("/api/clubes/palmeiras/recordes").json()) == 1

    # Limpeza via admin
    assert client.delete(f"/api/admin/marcos/{marco_id}", headers=headers).status_code == 204
    assert client.delete(f"/api/admin/recordes/{rec_id}", headers=headers).status_code == 204
    assert client.delete(f"/api/admin/midias/{midia_id}", headers=headers).status_code == 204
