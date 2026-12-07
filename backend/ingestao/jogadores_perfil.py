import re
from datetime import date

import httpx
from bs4 import BeautifulSoup
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entidades import Jogador
from ingestao.persistencia import ResumoIngestao, registrar_log_ingestao

VERDAZZO_BASE_URL = "https://www.verdazzo.com.br"
WIKIDATA_API_URL = "https://www.wikidata.org/w/api.php"
USER_AGENT = "DossieDoFutebol/0.1 (contato@dossiedofutebol.local)"


def parse_ficha_verdazzo_jogador(html: str) -> dict:
    """Extrai posição, nome completo e data de nascimento da página /jogadores/{slug}/."""
    soup = BeautifulSoup(html, "html.parser")
    texto = " ".join(soup.get_text(" ", strip=True).split())
    dados: dict = {}

    m_pos = re.search(
        r"Posição\s+([A-Za-zÀ-ÿ\- ]+?)\s+(?:Nome Completo|Nascimento|Estreia)",
        texto,
    )
    if m_pos:
        dados["posicao"] = m_pos.group(1).strip()[:60]

    m_nome = re.search(
        r"Nome Completo\s+([A-Za-zÀ-ÿ'´`\- ]+?)\s+(?:Nascimento|Naturalidade|Estreia)",
        texto,
    )
    if m_nome:
        dados["nome_completo"] = m_nome.group(1).strip()[:200]

    m_nasc = re.search(r"Nascimento\s+(\d{2})/(\d{2})/(\d{4})", texto)
    if m_nasc:
        try:
            dados["data_nascimento"] = date(
                int(m_nasc.group(3)), int(m_nasc.group(2)), int(m_nasc.group(1))
            )
        except ValueError:
            pass

    return dados


def _converter_altura_cm(valor_raw: str | None) -> int | None:
    if not valor_raw:
        return None
    try:
        num = float(str(valor_raw).replace("+", "").strip())
    except ValueError:
        return None
    if 1.2 <= num <= 2.3:
        return round(num * 100)
    if 120 <= num <= 230:
        return round(num)
    return None


def _converter_peso_kg(valor_raw: str | None) -> int | None:
    if not valor_raw:
        return None
    try:
        num = float(str(valor_raw).replace("+", "").strip())
    except ValueError:
        return None
    if 40 <= num <= 140:
        return round(num)
    return None


def buscar_biometria_wikidata(
    nome_busca: str,
    *,
    client: httpx.Client,
) -> tuple[int | None, int | None]:
    """Busca altura (cm) e peso (kg) de um futebolista na API pública da Wikidata."""
    resp = client.get(
        WIKIDATA_API_URL,
        params={
            "action": "wbsearchentities",
            "search": nome_busca,
            "language": "pt",
            "limit": 4,
            "format": "json",
        },
        headers={"User-Agent": USER_AGENT},
    )
    if resp.status_code != 200:
        return None, None
    candidatos = resp.json().get("search", [])
    qid: str | None = None
    for cand in candidatos:
        desc = (cand.get("description") or "").lower()
        if any(
            p in desc
            for p in ("futebol", "football", "soccer", "goleiro", "atacante", "zagueiro", "meia")
        ):
            qid = cand.get("id")
            break
    if not qid:
        return None, None

    ent_resp = client.get(
        f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json",
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
    )
    if ent_resp.status_code != 200:
        return None, None
    claims = ent_resp.json().get("entities", {}).get(qid, {}).get("claims", {})
    alt_raw = (
        claims.get("P2048", [{}])[0]
        .get("mainsnak", {})
        .get("datavalue", {})
        .get("value", {})
        .get("amount")
    )
    peso_raw = (
        claims.get("P2067", [{}])[0]
        .get("mainsnak", {})
        .get("datavalue", {})
        .get("value", {})
        .get("amount")
    )
    return _converter_altura_cm(alt_raw), _converter_peso_kg(peso_raw)


def enriquecer_perfis_jogadores(
    db: Session,
    *,
    limite: int = 60,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Completa posição, nascimento, altura e peso dos jogadores sem sobrescrever curados."""
    jogadores = db.scalars(
        select(Jogador)
        .where(
            Jogador.curado_manual.is_(False),
            (
                Jogador.posicao.is_(None)
                | Jogador.data_nascimento.is_(None)
                | Jogador.altura_cm.is_(None)
            ),
        )
        .order_by(Jogador.jogos_historico.desc(), Jogador.id.desc())
        .limit(limite)
    ).all()

    resumo = ResumoIngestao()

    def _executar(http: httpx.Client) -> None:
        for jog in jogadores:
            mudou = False
            if jog.posicao is None or jog.data_nascimento is None or jog.nome_completo is None:
                resp = http.get(
                    f"{VERDAZZO_BASE_URL}/jogadores/{jog.slug}/",
                    headers={"User-Agent": USER_AGENT},
                    follow_redirects=True,
                )
                if resp.status_code == 200:
                    ficha = parse_ficha_verdazzo_jogador(resp.text)
                    if jog.posicao is None and ficha.get("posicao"):
                        jog.posicao = ficha["posicao"]
                        mudou = True
                    if jog.nome_completo is None and ficha.get("nome_completo"):
                        jog.nome_completo = ficha["nome_completo"]
                        mudou = True
                    if jog.data_nascimento is None and ficha.get("data_nascimento"):
                        jog.data_nascimento = ficha["data_nascimento"]
                        mudou = True

            if jog.altura_cm is None or jog.peso_kg is None:
                termo = jog.nome_completo or jog.nome
                alt, peso = buscar_biometria_wikidata(termo, client=http)
                if not alt and jog.nome_completo and jog.nome_completo != jog.nome:
                    alt, peso = buscar_biometria_wikidata(jog.nome, client=http)
                if jog.altura_cm is None and alt:
                    jog.altura_cm = alt
                    mudou = True
                if jog.peso_kg is None and peso:
                    jog.peso_kg = peso
                    mudou = True

            if mudou:
                resumo.atualizados += 1
        db.commit()

    if client is not None:
        _executar(client)
    else:
        with httpx.Client(timeout=20.0) as http:
            _executar(http)

    registrar_log_ingestao(
        db,
        fonte="jogadores_perfil",
        status="sucesso",
        resumo=resumo,
        detalhes=f"Jogadores verificados: {len(jogadores)}",
    )
    db.commit()
    return resumo
