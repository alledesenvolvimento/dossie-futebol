import re
from datetime import date
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entidades import EdicaoCompeticao, ParticipacaoPartida, Partida
from ingestao.persistencia import (
    ResumoIngestao,
    registrar_log_ingestao,
    resolver_ou_criar_clube,
    resolver_ou_criar_edicao,
    resolver_ou_criar_jogador,
    upsert_participacao_partida,
    upsert_partida,
    upsert_pessoa_clube,
)
from ingestao.seed_palmeiras import garantir_seed_palmeiras

VERDAZZO_BASE_URL = "https://www.verdazzo.com.br"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) DossieDoFutebol/0.1"


def _classificar_competicao_verdazzo(nome: str) -> tuple[str, str, bool]:
    low = nome.lower()
    if "amistoso" in low or "jogo-treino" in low or "jogo treino" in low:
        return "amistoso", "amistoso", False
    if "torneio" in low and ("amist" in low or "início" in low or "inicio" in low):
        return "torneio_amistoso", "amistoso", False
    if "copa rio" in low or "mundial" in low or "intercontinental" in low:
        return "internacional", "mundial", True
    if "libertadores" in low or "sul-americana" in low or "mercosul" in low or "recopa" in low:
        return "copa", "continental", True
    if "paulista" in low:
        return "estadual", "estadual", True
    if "copa" in low or "supercopa" in low or "taça" in low or "taca" in low:
        return "copa", "nacional", True
    return "liga", "nacional", True


def _parse_int_gol(texto: str) -> int | None:
    limpo = texto.strip()
    return int(limpo) if limpo.isdigit() else None


def _normalizar_url_logo(src: str | None) -> str | None:
    if not src:
        return None
    limpo = src.strip()
    if not limpo:
        return None
    if limpo.startswith("/"):
        return f"{VERDAZZO_BASE_URL}{limpo}"
    return limpo


def parse_ano_verdazzo(html: str, ano: int) -> list[dict]:
    """Extrai todas as partidas de uma página /ano/{ano} do Verdazzo."""
    soup = BeautifulSoup(html, "html.parser")
    partidas: list[dict] = []

    for tr in soup.find_all("tr"):
        placar = tr.find("div", class_="novo_placar")
        if not placar:
            continue

        tds = tr.find_all("td", recursive=False)
        if len(tds) < 3:
            continue

        data_txt = tds[0].get_text(strip=True)
        m_data = re.match(r"^(\d{2})/(\d{2})$", data_txt)
        if not m_data:
            continue
        dia, mes = int(m_data.group(1)), int(m_data.group(2))
        try:
            data_partida = date(ano, mes, dia)
        except ValueError:
            continue

        imgs = placar.find_all("img", class_="img-logo-tabela")
        if len(imgs) < 2:
            continue

        mandante_nome = (imgs[0].get("title") or imgs[0].get("alt") or "").strip() or "Palmeiras"
        visitante_nome = (imgs[1].get("title") or imgs[1].get("alt") or "").strip() or "Palmeiras"

        mandante_logo = _normalizar_url_logo(imgs[0].get("src"))
        visitante_logo = _normalizar_url_logo(imgs[1].get("src"))

        gols_divs = placar.find_all("div", class_="gol")
        if len(gols_divs) < 2:
            continue
        gols_m = _parse_int_gol(gols_divs[0].get_text(strip=True))
        gols_v = _parse_int_gol(gols_divs[1].get_text(strip=True))

        comp_link = tds[2].find("a")
        competicao_nome = (
            comp_link.get_text(strip=True) if comp_link else tds[2].get_text(strip=True)
        ) or "Amistoso"

        id_externo = f"verdazzo-{data_partida.isoformat()}-{mandante_nome}-{visitante_nome}"
        if len(tds) >= 4:
            jogo_link = tds[3].find("a", href=True)
            if jogo_link:
                path = urlparse(jogo_link["href"]).path.strip("/")
                if path:
                    id_externo = path

        partidas.append(
            {
                "id_externo": id_externo,
                "data_partida": data_partida,
                "temporada": str(ano),
                "competicao_nome": competicao_nome,
                "mandante_nome": mandante_nome,
                "mandante_logo": mandante_logo,
                "visitante_nome": visitante_nome,
                "visitante_logo": visitante_logo,
                "gols_mandante": gols_m,
                "gols_visitante": gols_v,
                "status": (
                    "finalizada" if (gols_m is not None and gols_v is not None) else "agendada"
                ),
            }
        )

    return partidas


def importar_anos_verdazzo(
    db: Session,
    *,
    ano_inicio: int = 1915,
    ano_fim: int = 2026,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Importa todos os jogos do Palmeiras do Verdazzo para o intervalo de anos informado."""
    garantir_seed_palmeiras(db)
    resumo_total = ResumoIngestao()

    def _executar(http: httpx.Client) -> None:
        for ano in range(ano_inicio, ano_fim + 1):
            resp = http.get(
                f"{VERDAZZO_BASE_URL}/ano/{ano}",
                headers={"User-Agent": USER_AGENT},
                follow_redirects=True,
            )
            if resp.status_code == 404:
                continue
            resp.raise_for_status()

            itens = parse_ano_verdazzo(resp.text, ano)
            for item in itens:
                categoria, ambito, oficial = _classificar_competicao_verdazzo(
                    item["competicao_nome"]
                )
                edicao = resolver_ou_criar_edicao(
                    db,
                    nome_competicao=item["competicao_nome"],
                    temporada=item["temporada"],
                    categoria=categoria,
                    ambito=ambito,
                    oficial=oficial,
                )
                mandante = resolver_ou_criar_clube(
                    db,
                    item["mandante_nome"],
                    escudo_url=item["mandante_logo"],
                )
                if mandante.escudo_url is None and item["mandante_logo"]:
                    mandante.escudo_url = item["mandante_logo"]

                visitante = resolver_ou_criar_clube(
                    db,
                    item["visitante_nome"],
                    escudo_url=item["visitante_logo"],
                )
                if visitante.escudo_url is None and item["visitante_logo"]:
                    visitante.escudo_url = item["visitante_logo"]

                resultado = upsert_partida(
                    db,
                    edicao_id=edicao.id,
                    data_partida=item["data_partida"],
                    hora_partida=None,
                    estadio_id=None,
                    mandante_id=mandante.id,
                    visitante_id=visitante.id,
                    gols_mandante=item["gols_mandante"],
                    gols_visitante=item["gols_visitante"],
                    status=item["status"],
                    fonte_origem="verdazzo",
                    fonte_id_externo=item["id_externo"],
                )
                resumo_total.somar(resultado)
            db.commit()

    if client is not None:
        _executar(client)
    else:
        with httpx.Client(timeout=25.0) as http:
            _executar(http)

    registrar_log_ingestao(
        db,
        fonte="verdazzo",
        status="sucesso",
        resumo=resumo_total,
        detalhes=f"Anos {ano_inicio}..{ano_fim}",
    )
    db.commit()
    return resumo_total


def parse_tecnicos_verdazzo(html: str) -> list[dict]:
    """Extrai estatísticas históricas dos treinadores do Palmeiras no Verdazzo."""
    soup = BeautifulSoup(html, "html.parser")
    tecnicos: list[dict] = []
    for tr in soup.find_all("tr"):
        celulas = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
        # Esperado: ['#', 'Técnico', 'Títulos', 'J', 'V', 'E', 'D', 'GP', 'GC', 'SG', '%']
        if len(celulas) < 10:
            continue
        if not celulas[0].isdigit():
            continue
        nome = celulas[1].strip()
        if not nome:
            continue
        try:
            titulos = int(celulas[2] or 0)
            jogos = int(celulas[3])
            vitorias = int(celulas[4])
            empates = int(celulas[5])
            derrotas = int(celulas[6])
            gp = int(celulas[7])
            gc = int(celulas[8])
        except ValueError:
            continue
        tecnicos.append(
            {
                "nome": nome,
                "titulos_total": titulos,
                "jogos": jogos,
                "vitorias": vitorias,
                "empates": empates,
                "derrotas": derrotas,
                "gols_pro": gp,
                "gols_contra": gc,
            }
        )
    return tecnicos


def importar_tecnicos_verdazzo(
    db: Session,
    *,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Importa estatísticas de todos os treinadores históricos do Palmeiras do Verdazzo."""
    palmeiras = garantir_seed_palmeiras(db)
    resumo = ResumoIngestao()

    def _executar(http: httpx.Client) -> None:
        resp = http.get(
            f"{VERDAZZO_BASE_URL}/almanaque-detalhes/?item=tecnicos",
            headers={"User-Agent": USER_AGENT},
            follow_redirects=True,
        )
        resp.raise_for_status()
        for item in parse_tecnicos_verdazzo(resp.text):
            resultado = upsert_pessoa_clube(
                db,
                clube_id=palmeiras.id,
                nome=item["nome"],
                papel="treinador",
                titulos_total=item["titulos_total"],
                jogos=item["jogos"],
                vitorias=item["vitorias"],
                empates=item["empates"],
                derrotas=item["derrotas"],
                gols_pro=item["gols_pro"],
                gols_contra=item["gols_contra"],
            )
            resumo.somar(resultado)
        db.commit()

    if client is not None:
        _executar(client)
    else:
        with httpx.Client(timeout=20.0) as http:
            _executar(http)

    registrar_log_ingestao(
        db,
        fonte="verdazzo_tecnicos",
        status="sucesso",
        resumo=resumo,
        detalhes="Almanaque de treinadores",
    )
    db.commit()
    return resumo


def parse_jogadores_verdazzo(html: str) -> list[dict]:
    """Extrai o ranking histórico de jogadores do Palmeiras no Verdazzo."""
    soup = BeautifulSoup(html, "html.parser")
    jogadores: list[dict] = []
    for tr in soup.find_all("tr"):
        celulas = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
        # Esperado: ['#', 'Jogador', 'Títulos', 'J', 'V', 'E', 'D', 'Gols', ...]
        if len(celulas) < 8 or not celulas[0].isdigit():
            continue
        nome = celulas[1].strip()
        if not nome:
            continue
        try:
            titulos = int(celulas[2] or 0)
            jogos = int(celulas[3])
            vitorias = int(celulas[4])
            empates = int(celulas[5])
            derrotas = int(celulas[6])
            gols = int(celulas[7])
        except ValueError:
            continue
        jogadores.append(
            {
                "nome": nome,
                "titulos_historico": titulos,
                "jogos_historico": jogos,
                "vitorias_historico": vitorias,
                "empates_historico": empates,
                "derrotas_historico": derrotas,
                "gols_historico": gols,
            }
        )
    return jogadores


def importar_jogadores_verdazzo(
    db: Session,
    *,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Importa os 200+ jogadores históricos do Palmeiras do Verdazzo."""
    garantir_seed_palmeiras(db)
    resumo = ResumoIngestao()

    def _executar(http: httpx.Client) -> None:
        resp = http.get(
            f"{VERDAZZO_BASE_URL}/almanaque-detalhes/?item=jogadores",
            headers={"User-Agent": USER_AGENT},
            follow_redirects=True,
        )
        resp.raise_for_status()
        for item in parse_jogadores_verdazzo(resp.text):
            jogador = resolver_ou_criar_jogador(db, nome=item["nome"])
            if jogador.curado_manual:
                resumo.ignorados_curados += 1
                continue
            jogador.jogos_historico = item["jogos_historico"]
            jogador.vitorias_historico = item["vitorias_historico"]
            jogador.empates_historico = item["empates_historico"]
            jogador.derrotas_historico = item["derrotas_historico"]
            jogador.gols_historico = item["gols_historico"]
            jogador.titulos_historico = item["titulos_historico"]
            resumo.atualizados += 1
        db.commit()

    if client is not None:
        _executar(client)
    else:
        with httpx.Client(timeout=25.0) as http:
            _executar(http)

    registrar_log_ingestao(
        db,
        fonte="verdazzo_jogadores",
        status="sucesso",
        resumo=resumo,
        detalhes="Almanaque de jogadores",
    )
    db.commit()
    return resumo


def parse_escalacao_palmeiras_verdazzo(html: str) -> list[dict]:
    """Extrai a escalação do Palmeiras de uma página /jogo/ do Verdazzo."""
    soup = BeautifulSoup(html, "html.parser")
    tabela = soup.find("table", class_="tabela-escalacao-jogadores-palmeiras")
    if not tabela:
        return []

    escalados: list[dict] = []
    for tr in tabela.find_all("tr"):
        link = tr.find("a", href=True)
        if not link:
            continue
        href = (link.get("href") or "").lower()
        if "/tecnico/" in href or (href.startswith("http") and "/jogadores/" not in href):
            continue
        nome = link.get_text(" ", strip=True)
        if not nome:
            continue
        img_foto = tr.find("img", class_="imagem-escalacao")
        foto_url = _normalizar_url_logo(img_foto.get("src")) if img_foto else None

        eventos = [img.get("src", "").lower() for img in tr.find_all("img", class_="imagem-evento")]
        gols = sum(
            1 for src in eventos if "bola_verde" in src or ("gol" in src and "contra" not in src)
        )
        amarelos = sum(1 for src in eventos if "amarelo" in src)
        vermelho = any("vermelho" in src for src in eventos)
        titular = not any("troca_entra" in src for src in eventos)

        escalados.append(
            {
                "nome": nome,
                "foto_url": foto_url,
                "titular": titular,
                "gols": gols,
                "cartoes_amarelos": amarelos,
                "cartao_vermelho": vermelho,
            }
        )
    return escalados


def importar_escalacoes_verdazzo(
    db: Session,
    *,
    ano_inicio: int = 2025,
    ano_fim: int = 2026,
    limite: int = 160,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Importa escalações reais do Palmeiras para partidas sem participações registradas."""
    palmeiras = garantir_seed_palmeiras(db)
    sub_com_esc = select(ParticipacaoPartida.partida_id).distinct()
    temporadas = [str(a) for a in range(ano_inicio, ano_fim + 1)]
    partidas = db.scalars(
        select(Partida)
        .join(EdicaoCompeticao, Partida.edicao_id == EdicaoCompeticao.id)
        .where(
            Partida.fonte_origem == "verdazzo",
            Partida.fonte_id_externo.like("jogo/%"),
            Partida.status == "finalizada",
            EdicaoCompeticao.temporada.in_(temporadas),
            Partida.id.not_in(sub_com_esc),
        )
        .order_by(Partida.data_partida.desc())
        .limit(limite)
    ).all()

    resumo = ResumoIngestao()

    def _executar(http: httpx.Client) -> None:
        for p in partidas:
            resp = http.get(
                f"{VERDAZZO_BASE_URL}/{p.fonte_id_externo}/",
                headers={"User-Agent": USER_AGENT},
                follow_redirects=True,
            )
            if resp.status_code != 200:
                continue
            for item in parse_escalacao_palmeiras_verdazzo(resp.text):
                jogador = resolver_ou_criar_jogador(db, nome=item["nome"])
                if jogador.foto_url is None and item["foto_url"]:
                    jogador.foto_url = item["foto_url"]
                resultado = upsert_participacao_partida(
                    db,
                    partida_id=p.id,
                    jogador_id=jogador.id,
                    clube_id=palmeiras.id,
                    gols=item["gols"],
                    titular=item["titular"],
                )
                # Atualiza cartões na participação
                part = db.scalar(
                    select(ParticipacaoPartida).where(
                        ParticipacaoPartida.partida_id == p.id,
                        ParticipacaoPartida.jogador_id == jogador.id,
                        ParticipacaoPartida.clube_id == palmeiras.id,
                    )
                )
                if part:
                    part.cartoes_amarelos = item["cartoes_amarelos"]
                    part.cartao_vermelho = item["cartao_vermelho"]
                resumo.somar(resultado)
        db.commit()

    if client is not None:
        _executar(client)
    else:
        with httpx.Client(timeout=25.0) as http:
            _executar(http)

    registrar_log_ingestao(
        db,
        fonte="verdazzo_escalacoes",
        status="sucesso",
        resumo=resumo,
        detalhes=f"Anos {ano_inicio}..{ano_fim}",
    )
    db.commit()
    return resumo
