from pathlib import Path

import httpx
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.database import Base
from app.models.entidades import Clube, Competicao, Conquista, Partida
from ingestao.api_football import processar_fixtures_api_football
from ingestao.importador_historico import importar_arquivo_historico
from ingestao.persistencia import resolver_ou_criar_clube
from ingestao.seed_palmeiras import garantir_seed_palmeiras
from ingestao.thesportsdb import enriquecer_escudos_thesportsdb
from ingestao.verdazzo import importar_anos_verdazzo, parse_ano_verdazzo
from ingestao.videos import buscar_videos_verdazzo, extrair_embeds_youtube_html


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    session_local = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    with session_local() as session:
        yield session


def test_seed_palmeiras_idempotente_e_resolve_palestra_italia(db_session: Session) -> None:
    p1 = garantir_seed_palmeiras(db_session)
    p2 = garantir_seed_palmeiras(db_session)
    db_session.commit()

    assert p1.id == p2.id
    total_clubes = db_session.scalar(select(func.count()).select_from(Clube))
    assert total_clubes == 1

    resolvido = resolver_ou_criar_clube(db_session, "Palestra Itália")
    assert resolvido.id == p1.id


def test_importador_historico_idempotente_com_amistoso(db_session: Session) -> None:
    amostra = Path(__file__).resolve().parents[2] / "dados" / "palmeiras_amostra.json"

    r1 = importar_arquivo_historico(db_session, amostra)
    assert r1.inseridos == 5  # 3 partidas + 2 conquistas
    assert r1.ignorados_curados == 0

    r2 = importar_arquivo_historico(db_session, amostra)
    assert r2.inseridos == 0
    assert r2.atualizados == 5

    palmeiras = db_session.scalar(select(Clube).where(Clube.slug == "palmeiras"))
    assert palmeiras is not None
    partidas = db_session.scalars(select(Partida)).all()
    assert len(partidas) == 3

    amistoso = db_session.scalar(select(Competicao).where(Competicao.slug == "amistoso"))
    assert amistoso is not None
    assert amistoso.oficial is False


def test_protecao_contra_sobrescrita_curada(db_session: Session) -> None:
    amostra = Path(__file__).resolve().parents[2] / "dados" / "palmeiras_amostra.json"
    importar_arquivo_historico(db_session, amostra)

    partida = db_session.scalar(
        select(Partida).where(Partida.fonte_id_externo == "hist-1915-01-24-savoya")
    )
    assert partida is not None
    partida.curado_manual = True
    partida.observacoes_curadas = "Primeiro jogo oficial/amistoso com vitória registrada."
    partida.gols_visitante = 99

    conquista = db_session.scalar(select(Conquista).where(Conquista.ano == 1999))
    assert conquista is not None
    conquista.curado_manual = True
    conquista.titulo_exibicao = "Libertadores 1999 (Curado)"
    db_session.commit()

    resumo = importar_arquivo_historico(db_session, amostra)
    assert resumo.ignorados_curados == 2

    db_session.refresh(partida)
    db_session.refresh(conquista)
    assert partida.gols_visitante == 99
    assert partida.observacoes_curadas == "Primeiro jogo oficial/amistoso com vitória registrada."
    assert conquista.titulo_exibicao == "Libertadores 1999 (Curado)"


def test_api_football_processa_oficial_e_amistoso(db_session: Session) -> None:
    fixtures = [
        {
            "fixture": {
                "id": 9001,
                "date": "2026-02-15T19:00:00+00:00",
                "status": {"short": "FT"},
                "venue": {"name": "Allianz Parque", "city": "São Paulo"},
            },
            "league": {"id": 71, "name": "Serie A", "type": "League", "season": 2026},
            "teams": {
                "home": {"id": 121, "name": "Palmeiras", "logo": "https://img/pal.png"},
                "away": {"id": 127, "name": "Flamengo", "logo": "https://img/fla.png"},
            },
            "goals": {"home": 2, "away": 1},
            "score": {"penalty": {"home": None, "away": None}},
        },
        {
            "fixture": {
                "id": 9002,
                "date": "2026-01-10T16:00:00+00:00",
                "status": {"short": "FT"},
                "venue": {"name": "Arena Barueri", "city": "Barueri"},
            },
            "league": {"id": 667, "name": "Friendlies Clubs", "type": "Cup", "season": 2026},
            "teams": {
                "home": {"id": 121, "name": "Palmeiras", "logo": None},
                "away": {"id": 9999, "name": "Guarani", "logo": None},
            },
            "goals": {"home": 3, "away": 0},
            "score": {"penalty": {"home": None, "away": None}},
        },
    ]

    resumo = processar_fixtures_api_football(db_session, fixtures)
    assert resumo.inseridos == 2

    amistoso = db_session.scalar(
        select(Competicao).where(Competicao.slug == "friendlies-clubs")
    )
    assert amistoso is not None
    assert amistoso.oficial is False
    assert amistoso.categoria == "amistoso"


def test_thesportsdb_enriquece_escudo_sem_sobrescrever_existente(db_session: Session) -> None:
    palmeiras = garantir_seed_palmeiras(db_session)
    juventus = resolver_ou_criar_clube(db_session, "Juventus", pais="Itália")
    juventus.escudo_url = "https://curado.local/juventus.png"
    db_session.commit()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "teams": [
                    {
                        "strTeam": "Palmeiras",
                        "strSport": "Soccer",
                        "strBadge": "https://www.thesportsdb.com/images/media/team/badge/palmeiras.png",
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    resumo = enriquecer_escudos_thesportsdb(db_session, client=client)

    db_session.refresh(palmeiras)
    db_session.refresh(juventus)
    assert resumo.atualizados == 1
    assert palmeiras.escudo_url == "https://www.thesportsdb.com/images/media/team/badge/palmeiras.png"
    assert juventus.escudo_url == "https://curado.local/juventus.png"


def test_verdazzo_parser_e_importacao_idempotente(db_session: Session) -> None:
    html = """
    <table>
      <tr>
        <td>24/01</td>
        <td>
          <div class="novo_placar">
            <img class="img-logo-tabela" src="https://verdazzo/savoya.png" title="Savoya" />
            <div class="gol"><div><div>0</div></div></div>
            <div class="gol"><div><div>2</div></div></div>
            <img class="img-logo-tabela" src="https://verdazzo/palestra.png"
                 title="Palestra Itália" />
          </div>
        </td>
        <td><a href="/campeonato/amistoso/">Amistoso</a></td>
        <td><a href="https://www.verdazzo.com.br/jogo/24-01-1915-savoya-x-palestra-italia/">ver</a></td>
      </tr>
    </table>
    """
    itens = parse_ano_verdazzo(html, 1915)
    assert len(itens) == 1
    assert itens[0]["mandante_nome"] == "Savoya"
    assert itens[0]["visitante_nome"] == "Palestra Itália"
    assert itens[0]["gols_visitante"] == 2

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    r1 = importar_anos_verdazzo(db_session, ano_inicio=1915, ano_fim=1915, client=client)
    r2 = importar_anos_verdazzo(db_session, ano_inicio=1915, ano_fim=1915, client=client)
    assert r1.inseridos == 1
    assert r2.inseridos == 0
    assert r2.atualizados == 1


def test_extracao_e_busca_videos_verdazzo(db_session: Session) -> None:
    html_ano = """
    <table>
      <tr>
        <td>06/12</td>
        <td>
          <div class="novo_placar">
            <img class="img-logo-tabela" src="https://verdazzo/gremio.png" title="Grêmio" />
            <div class="gol"><div><div>1</div></div></div>
            <div class="gol"><div><div>2</div></div></div>
            <img class="img-logo-tabela" src="https://verdazzo/pal.png" title="" />
          </div>
        </td>
        <td><a href="/campeonato/copa-do-brasil/">Copa do Brasil</a></td>
        <td><a href="https://www.verdazzo.com.br/jogo/06-12-2026-gremio-x-palmeiras/">ver</a></td>
      </tr>
    </table>
    """
    html_jogo = (
        '<iframe src="https://www.youtube.com/embed/POS123456"></iframe>'
        '<div>Melhores momentos <iframe src="https://www.youtube.com/embed/DVE46_q8BZ0?feature=oembed"></iframe></div>'
    )
    assert extrair_embeds_youtube_html(html_jogo) == [
        "https://www.youtube.com/embed/DVE46_q8BZ0",
        "https://www.youtube.com/embed/POS123456",
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "/ano/" in url:
            return httpx.Response(200, text=html_ano)
        if "youtube.com/oembed" in url:
            if "POS123456" in url:
                return httpx.Response(200, json={"title": "Pós-jogo: Análise da partida"})
            return httpx.Response(200, json={"title": "Grêmio 1 x 2 Palmeiras | Melhores Momentos"})
        return httpx.Response(200, text=html_jogo)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    importar_anos_verdazzo(db_session, ano_inicio=2026, ano_fim=2026, client=client)
    res_vid = buscar_videos_verdazzo(db_session, limite=10, client=client)
    assert res_vid.inseridos == 1

    # Idempotente: rodar novamente não duplica
    res_vid2 = buscar_videos_verdazzo(db_session, limite=10, client=client)
    assert res_vid2.inseridos == 0
