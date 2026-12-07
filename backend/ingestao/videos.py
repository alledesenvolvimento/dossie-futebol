import re
from datetime import date

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entidades import Clube, Midia, Partida
from ingestao.persistencia import ResumoIngestao, registrar_log_ingestao

VERDAZZO_BASE_URL = "https://www.verdazzo.com.br"
SCOREBAT_API_URL = "https://www.scorebat.com/video-api/v3/"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) DossieDoFutebol/0.1"

_YT_EMBED_RE = re.compile(r"https?://(?:www\.)?youtube\.com/embed/([a-zA-Z0-9_-]{6,20})")
_SCOREBAT_EMBED_RE = re.compile(r"https?://(?:www\.)?scorebat\.com/embed/[^\s\"'<>]+")
_TERMOS_BLOQUEADOS = (
    "pós-jogo",
    "pos-jogo",
    "pós jogo",
    "pos jogo",
    "pré-jogo",
    "pre-jogo",
    "coletiva",
    "análise",
    "analise",
    "react",
)


def extrair_embeds_youtube_html(html: str) -> list[str]:
    """Extrai URLs limpas de embed do YouTube encontradas no HTML, priorizando melhores momentos."""
    vistos: set[str] = set()
    prioritarios: list[str] = []
    demais: list[str] = []
    for m in _YT_EMBED_RE.finditer(html):
        video_id = m.group(1)
        url = f"https://www.youtube.com/embed/{video_id}"
        if url in vistos:
            continue
        vistos.add(url)
        contexto = html[max(0, m.start() - 250) : m.start()].lower()
        if any(t in contexto for t in _TERMOS_BLOQUEADOS):
            continue
        if "melhores momentos" in contexto or "gols" in contexto:
            prioritarios.append(url)
        else:
            demais.append(url)
    return prioritarios + demais


def _validar_titulo_youtube(url_embed: str, client: httpx.Client) -> tuple[bool, str | None]:
    """Consulta oEmbed público do YouTube para descartar vídeos de pós-jogo/análise."""
    m = _YT_EMBED_RE.search(url_embed)
    if not m:
        return True, None
    video_id = m.group(1)
    try:
        resp = client.get(
            "https://www.youtube.com/oembed",
            params={"url": f"https://www.youtube.com/watch?v={video_id}", "format": "json"},
            headers={"User-Agent": USER_AGENT},
        )
        if resp.status_code != 200:
            return True, None
        dados = resp.json()
        titulo = (dados.get("title") or "").strip()
        low = titulo.lower()
        if any(t in low for t in _TERMOS_BLOQUEADOS):
            return False, titulo
        return True, titulo or None
    except Exception:
        return True, None


def _salvar_midia_se_nova(
    db: Session,
    *,
    partida_id: int,
    provedor: str,
    url_ou_embed: str,
    titulo: str,
) -> bool:
    existente = db.scalar(
        select(Midia).where(
            Midia.entidade_tipo == "partida",
            Midia.entidade_id == partida_id,
            Midia.url_ou_embed == url_ou_embed,
        )
    )
    if existente is not None:
        return False

    db.add(
        Midia(
            entidade_tipo="partida",
            entidade_id=partida_id,
            tipo="melhores_momentos",
            provedor=provedor,
            url_ou_embed=url_ou_embed,
            titulo=titulo,
            curado_manual=False,
        )
    )
    db.flush()
    return True


def buscar_videos_verdazzo(
    db: Session,
    *,
    limite: int = 60,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Busca embeds do YouTube nas páginas de jogo do Verdazzo para partidas sem mídia."""
    sub_com_midia = select(Midia.entidade_id).where(Midia.entidade_tipo == "partida")
    partidas = db.scalars(
        select(Partida)
        .where(
            Partida.fonte_origem == "verdazzo",
            Partida.fonte_id_externo.like("jogo/%"),
            Partida.status == "finalizada",
            Partida.id.not_in(sub_com_midia),
        )
        .order_by(Partida.data_partida.desc(), Partida.id.desc())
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
            embeds = extrair_embeds_youtube_html(resp.text)
            for embed_url in embeds:
                valido, titulo_yt = _validar_titulo_youtube(embed_url, http)
                if not valido:
                    continue
                if _salvar_midia_se_nova(
                    db,
                    partida_id=p.id,
                    provedor="youtube",
                    url_ou_embed=embed_url,
                    titulo=(titulo_yt or f"Melhores momentos ({p.data_partida.isoformat()})")[:200],
                ):
                    resumo.inseridos += 1
                    break
        db.commit()

    if client is not None:
        _executar(client)
    else:
        with httpx.Client(timeout=20.0) as http:
            _executar(http)

    return resumo


def buscar_videos_scorebat(
    db: Session,
    *,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Consulta o feed gratuito do ScoreBat para jogos recentes do Palmeiras."""
    resumo = ResumoIngestao()
    palmeiras = db.scalar(select(Clube).where(Clube.slug == "palmeiras"))
    if not palmeiras:
        return resumo

    def _executar(http: httpx.Client) -> None:
        resp = http.get(SCOREBAT_API_URL, headers={"User-Agent": USER_AGENT})
        if resp.status_code != 200:
            return
        itens = resp.json().get("response", [])
        for item in itens:
            titulo = item.get("title") or ""
            if "palmeiras" not in titulo.lower():
                continue
            data_str = (item.get("date") or "")[:10]
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", data_str):
                continue
            data_jogo = date.fromisoformat(data_str)
            partida = db.scalar(
                select(Partida).where(
                    Partida.data_partida == data_jogo,
                    (Partida.mandante_id == palmeiras.id) | (Partida.visitante_id == palmeiras.id),
                )
            )
            if not partida:
                continue
            for v in item.get("videos", []):
                m = _SCOREBAT_EMBED_RE.search(v.get("embed") or "")
                if m and _salvar_midia_se_nova(
                    db,
                    partida_id=partida.id,
                    provedor="scorebat",
                    url_ou_embed=m.group(0),
                    titulo=titulo[:200],
                ):
                    resumo.inseridos += 1
                    break
        db.commit()

    if client is not None:
        _executar(client)
    else:
        with httpx.Client(timeout=20.0) as http:
            _executar(http)

    return resumo


def sincronizar_videos_palmeiras(
    db: Session,
    *,
    limite_verdazzo: int = 60,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Executa ScoreBat + Verdazzo e grava log consolidado."""
    r_sb = buscar_videos_scorebat(db, client=client)
    r_vz = buscar_videos_verdazzo(db, limite=limite_verdazzo, client=client)
    total = ResumoIngestao(
        inseridos=r_sb.inseridos + r_vz.inseridos,
        atualizados=r_sb.atualizados + r_vz.atualizados,
        ignorados_curados=r_sb.ignorados_curados + r_vz.ignorados_curados,
    )
    registrar_log_ingestao(
        db,
        fonte="videos",
        status="sucesso",
        resumo=total,
        detalhes=f"ScoreBat={r_sb.inseridos}, Verdazzo={r_vz.inseridos}",
    )
    db.commit()
    return total
