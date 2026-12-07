from urllib.parse import quote

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entidades import Clube
from ingestao.persistencia import ResumoIngestao, registrar_log_ingestao

WIKIPEDIA_APIS = (
    "https://pt.wikipedia.org/api/rest_v1/page/summary",
    "https://en.wikipedia.org/api/rest_v1/page/summary",
)
USER_AGENT = "DossieDoFutebol/0.1 (contato@dossiedofutebol.local)"


def buscar_imagem_wikipedia(nome_busca: str, *, client: httpx.Client) -> str | None:
    """Busca thumbnail/imagem principal do clube na API pública da Wikipedia."""
    titulo = quote(nome_busca.replace(" ", "_"))
    for base_url in WIKIPEDIA_APIS:
        resp = client.get(
            f"{base_url}/{titulo}",
            headers={"User-Agent": USER_AGENT},
            follow_redirects=True,
        )
        if resp.status_code != 200:
            continue
        dados = resp.json()
        thumb = (dados.get("thumbnail") or {}).get("source")
        orig = (dados.get("originalimage") or {}).get("source")
        if orig or thumb:
            return orig or thumb
    return None


def enriquecer_escudos_wikipedia(
    db: Session,
    *,
    client: httpx.Client | None = None,
) -> ResumoIngestao:
    """Preenche escudo_url faltante (ou atualiza thumbnails da Wikimedia para original SVG/HD)."""
    clubes = db.scalars(
        select(Clube).where(
            (Clube.escudo_url.is_(None)) | (Clube.escudo_url.contains("thumb.wikimedia.org"))
        )
    ).all()
    resumo = ResumoIngestao()

    def _processar(http: httpx.Client) -> None:
        for clube in clubes:
            img = buscar_imagem_wikipedia(clube.nome, client=http)
            if not img and clube.nome_curto != clube.nome:
                img = buscar_imagem_wikipedia(clube.nome_curto, client=http)
            if img:
                clube.escudo_url = img
                resumo.atualizados += 1

    if client is not None:
        _processar(client)
    else:
        with httpx.Client(timeout=20.0) as http:
            _processar(http)

    registrar_log_ingestao(
        db,
        fonte="wikipedia",
        status="sucesso",
        resumo=resumo,
        detalhes=f"Clubes sem escudo verificados: {len(clubes)}",
    )
    db.commit()
    return resumo
