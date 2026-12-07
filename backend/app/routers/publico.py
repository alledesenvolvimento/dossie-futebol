from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.entidades import Clube
from app.schemas.publico import (
    AdversarioResumoOut,
    ClubeResumoOut,
    ConquistaOut,
    DashboardClubeOut,
    JogadorFichaOut,
    JogadorResumoOut,
    MarcoHistoricoOut,
    PartidaItemOut,
    PartidaListaOut,
    PessoaClubeOut,
    RecordeOut,
    TorneioResumoOut,
)
from app.services import dossie_service

router = APIRouter(prefix="/api", tags=["Público"])


def _exigir_clube(db: Session, slug: str) -> Clube:
    clube = dossie_service.obter_clube_por_slug(db, slug)
    if not clube:
        raise HTTPException(status_code=404, detail="Clube não encontrado no portal.")
    return clube


@router.get("/clubes/{slug}", response_model=ClubeResumoOut)
def obter_clube(
    slug: str,
    oficial: bool | None = Query(default=None, description="Filtrar por jogos oficiais/amistosos"),
    temporada: str | None = Query(default=None, description="Filtrar por ano/temporada"),
    db: Session = Depends(get_db),
) -> ClubeResumoOut:
    clube = _exigir_clube(db, slug)
    return dossie_service.montar_resumo_clube(db, clube, oficial=oficial, temporada=temporada)


@router.get("/clubes/{slug}/dashboard", response_model=DashboardClubeOut)
def obter_dashboard_clube(
    slug: str,
    oficial: bool | None = Query(default=None),
    temporada: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> DashboardClubeOut:
    clube = _exigir_clube(db, slug)
    return dossie_service.obter_dashboard_clube(
        db, clube.id, oficial=oficial, temporada=temporada
    )


@router.get("/clubes/{slug}/partidas", response_model=PartidaListaOut)
def listar_partidas_clube(
    slug: str,
    oficial: bool | None = Query(default=None),
    temporada: str | None = Query(default=None),
    categoria: str | None = Query(default=None),
    competicao_id: int | None = Query(default=None),
    adversario: str | None = Query(default=None),
    mando: Literal["casa", "fora"] | None = Query(default=None),
    busca: str | None = Query(default=None, max_length=80),
    apenas_finalizadas: bool = Query(default=True),
    pagina: int = Query(default=1, ge=1),
    tamanho_pagina: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> PartidaListaOut:
    clube = _exigir_clube(db, slug)
    return dossie_service.listar_partidas_clube(
        db,
        clube.id,
        oficial=oficial,
        temporada=temporada,
        categoria=categoria,
        competicao_id=competicao_id,
        adversario_slug=adversario,
        mando=mando,
        busca=busca,
        apenas_finalizadas=apenas_finalizadas,
        pagina=pagina,
        tamanho_pagina=tamanho_pagina,
    )


@router.get("/partidas/{partida_id}", response_model=PartidaItemOut)
def obter_partida(partida_id: int, db: Session = Depends(get_db)) -> PartidaItemOut:
    partida = dossie_service.obter_detalhe_partida(db, partida_id)
    if not partida:
        raise HTTPException(status_code=404, detail="Partida não encontrada.")
    return partida


@router.get("/clubes/{slug}/adversarios", response_model=list[AdversarioResumoOut])
def listar_adversarios(
    slug: str,
    oficial: bool | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[AdversarioResumoOut]:
    clube = _exigir_clube(db, slug)
    return dossie_service.listar_confrontos_diretos(db, clube.id, oficial=oficial)


@router.get("/clubes/{slug}/conquistas", response_model=list[ConquistaOut])
def listar_conquistas(
    slug: str,
    oficial: bool | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[ConquistaOut]:
    clube = _exigir_clube(db, slug)
    return dossie_service.listar_conquistas(db, clube.id, oficial=oficial)


@router.get("/clubes/{slug}/recordes", response_model=list[RecordeOut])
def listar_recordes(
    slug: str,
    categoria: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[RecordeOut]:
    clube = _exigir_clube(db, slug)
    return dossie_service.listar_recordes(db, clube.id, categoria=categoria)


@router.get("/clubes/{slug}/historia", response_model=list[MarcoHistoricoOut])
def listar_historia(slug: str, db: Session = Depends(get_db)) -> list[MarcoHistoricoOut]:
    clube = _exigir_clube(db, slug)
    return dossie_service.listar_marcos_historicos(db, clube.id)


@router.get("/clubes/{slug}/jogadores", response_model=list[JogadorResumoOut])
def listar_jogadores(
    slug: str,
    temporada: str | None = Query(default=None),
    busca: str | None = Query(default=None, max_length=80),
    db: Session = Depends(get_db),
) -> list[JogadorResumoOut]:
    clube = _exigir_clube(db, slug)
    return dossie_service.listar_jogadores_clube(
        db, clube.id, temporada=temporada, busca=busca
    )


@router.get("/jogadores/{jogador_slug}", response_model=JogadorFichaOut)
def obter_ficha_jogador(jogador_slug: str, db: Session = Depends(get_db)) -> JogadorFichaOut:
    ficha = dossie_service.obter_ficha_jogador(db, jogador_slug)
    if not ficha:
        raise HTTPException(status_code=404, detail="Jogador não encontrado.")
    return ficha


@router.get("/clubes/{slug}/torneios", response_model=list[TorneioResumoOut])
def listar_torneios(
    slug: str,
    oficial: bool | None = Query(default=None),
    temporada: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[TorneioResumoOut]:
    clube = _exigir_clube(db, slug)
    return dossie_service.listar_torneios_clube(
        db, clube.id, oficial=oficial, temporada=temporada
    )


@router.get("/clubes/{slug}/comissao", response_model=list[PessoaClubeOut])
def listar_comissao(
    slug: str,
    papel: Literal["treinador", "presidente", "diretor"] | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[PessoaClubeOut]:
    clube = _exigir_clube(db, slug)
    return dossie_service.listar_pessoas_clube(db, clube.id, papel=papel)
