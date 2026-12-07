from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.entidades import (
    Clube,
    Jogador,
    MarcoHistorico,
    Midia,
    ParticipacaoPartida,
    Partida,
    PessoaClube,
    Recorde,
)
from ingestao.importador_historico import importar_arquivo_historico


@pytest.fixture()
def client_e_db() -> tuple[TestClient, Session]:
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

    palmeiras = session.scalar(select(Clube).where(Clube.slug == "palmeiras"))
    partida_lib = session.scalar(
        select(Partida).where(Partida.fonte_id_externo == "hist-1999-06-16-deportivo-cali")
    )
    assert palmeiras is not None and partida_lib is not None

    jogador = Jogador(
        slug="evair",
        nome="Evair",
        posicao="Atacante",
        nacionalidade="Brasil",
    )
    session.add(jogador)
    session.flush()

    session.add(
        ParticipacaoPartida(
            partida_id=partida_lib.id,
            jogador_id=jogador.id,
            clube_id=palmeiras.id,
            titular=True,
            gols=1,
            assistencias=0,
        )
    )
    session.add(
        Recorde(
            clube_id=palmeiras.id,
            categoria="titulo",
            titulo="Maior campeão nacional",
            valor_destaque="12 títulos brasileiros",
            curado_manual=True,
        )
    )
    session.add(
        MarcoHistorico(
            clube_id=palmeiras.id,
            ano=1914,
            data_exata=date(1914, 8, 26),
            titulo="Fundação do Palestra Itália",
            narrativa_markdown="Nasce o Palestra Itália em São Paulo.",
            ordem=1,
            curado_manual=True,
        )
    )
    session.add(
        Midia(
            entidade_tipo="partida",
            entidade_id=partida_lib.id,
            tipo="melhores_momentos",
            provedor="youtube",
            url_ou_embed="https://www.youtube.com/embed/exemplo1999",
            titulo="Final Libertadores 1999",
            curado_manual=True,
        )
    )
    session.add(
        PessoaClube(
            clube_id=palmeiras.id,
            slug="oswaldo-brandao",
            nome="Oswaldo Brandão",
            papel="treinador",
            titulos_total=7,
            jogos=545,
            vitorias=316,
            empates=142,
            derrotas=87,
            gols_pro=1049,
            gols_contra=528,
            curado_manual=True,
        )
    )
    session.commit()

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


def test_obter_clube_resumo_e_filtros_oficiais_amistosos(
    client_e_db: tuple[TestClient, Session],
) -> None:
    client, _ = client_e_db

    resp_todos = client.get("/api/clubes/palmeiras")
    assert resp_todos.status_code == 200
    dados = resp_todos.json()
    assert dados["nome_curto"] == "Palmeiras"
    assert dados["estatisticas"]["jogos"] == 3
    assert dados["estatisticas"]["vitorias"] == 2
    assert dados["estatisticas"]["empates"] == 1
    assert dados["estatisticas"]["derrotas"] == 0
    assert dados["estatisticas"]["gols_pro"] == 6
    assert dados["estatisticas"]["gols_contra"] == 3
    assert dados["estatisticas"]["saldo_gols"] == 3
    assert dados["estatisticas"]["titulos_total"] == 2

    resp_oficiais = client.get("/api/clubes/palmeiras?oficial=true")
    assert resp_oficiais.status_code == 200
    assert resp_oficiais.json()["estatisticas"]["jogos"] == 2

    resp_amistosos = client.get("/api/clubes/palmeiras?oficial=false")
    assert resp_amistosos.status_code == 200
    assert resp_amistosos.json()["estatisticas"]["jogos"] == 1

    assert client.get("/api/clubes/clube-inexistente").status_code == 404


def test_listar_partidas_e_detalhe_com_midia(
    client_e_db: tuple[TestClient, Session],
) -> None:
    client, _ = client_e_db

    resp_casa = client.get("/api/clubes/palmeiras/partidas?mando=casa")
    assert resp_casa.status_code == 200
    lista = resp_casa.json()
    assert lista["total"] == 1
    partida = lista["items"][0]
    assert partida["visitante_nome"] == "Deportivo Cali"
    assert len(partida["midias"]) == 1
    assert partida["midias"][0]["provedor"] == "youtube"

    resp_detalhe = client.get(f"/api/partidas/{partida['id']}")
    assert resp_detalhe.status_code == 200
    assert resp_detalhe.json()["penaltis_mandante"] == 4

    assert client.get("/api/partidas/999999").status_code == 404


def test_adversarios_conquistas_recordes_historia_jogadores(
    client_e_db: tuple[TestClient, Session],
) -> None:
    client, _ = client_e_db

    adv = client.get("/api/clubes/palmeiras/adversarios")
    assert adv.status_code == 200
    assert len(adv.json()) == 3

    conq = client.get("/api/clubes/palmeiras/conquistas")
    assert conq.status_code == 200
    assert [c["ano"] for c in conq.json()] == [1999, 1951]

    rec = client.get("/api/clubes/palmeiras/recordes")
    assert rec.status_code == 200
    assert rec.json()[0]["titulo"] == "Maior campeão nacional"

    hist = client.get("/api/clubes/palmeiras/historia")
    assert hist.status_code == 200
    assert hist.json()[0]["ano"] == 1914

    jog = client.get("/api/clubes/palmeiras/jogadores")
    assert jog.status_code == 200
    assert jog.json()[0]["nome"] == "Evair"
    assert jog.json()[0]["gols"] == 1


def test_clube_por_temporada_e_dashboard(
    client_e_db: tuple[TestClient, Session],
) -> None:
    client, _ = client_e_db

    resp_1999 = client.get("/api/clubes/palmeiras?temporada=1999")
    assert resp_1999.status_code == 200
    stats_1999 = resp_1999.json()["estatisticas"]
    assert stats_1999["jogos"] == 1
    assert stats_1999["vitorias"] == 1
    assert stats_1999["titulos_total"] == 1

    dash = client.get("/api/clubes/palmeiras/dashboard")
    assert dash.status_code == 200
    payload = dash.json()
    assert payload["temporadas_disponiveis"] == ["1999", "1951", "1915"]
    assert len(payload["por_ano"]) == 3
    assert len(payload["por_mando"]) == 2
    assert len(payload["por_categoria"]) >= 2


def test_torneios_e_comissao_tecnica(
    client_e_db: tuple[TestClient, Session],
) -> None:
    client, _ = client_e_db

    torneios = client.get("/api/clubes/palmeiras/torneios")
    assert torneios.status_code == 200
    assert len(torneios.json()) == 3

    comissao = client.get("/api/clubes/palmeiras/comissao?papel=treinador")
    assert comissao.status_code == 200
    assert comissao.json()[0]["nome"] == "Oswaldo Brandão"
    assert comissao.json()[0]["jogos"] == 545

    jog_temp = client.get("/api/clubes/palmeiras/jogadores?temporada=1999")
    assert jog_temp.status_code == 200
    assert jog_temp.json()[0]["nome"] == "Evair"

    ficha = client.get("/api/jogadores/evair")
    assert ficha.status_code == 200
    assert ficha.json()["nome"] == "Evair"
    assert ficha.json()["temporadas"] == ["1999"]
    assert client.get("/api/jogadores/nao-existe").status_code == 404
