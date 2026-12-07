from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    exigir_admin,
    gerar_token_sessao,
    registrar_falha_login,
    verificar_rate_limit_login,
    verificar_senha_admin,
)
from app.models.entidades import (
    Clube,
    LogIngestao,
    MarcoHistorico,
    Midia,
    Partida,
    Recorde,
)
from app.schemas.admin import (
    ClubeAdminOut,
    ClubeAdminUpdateIn,
    LoginAdminIn,
    LoginAdminOut,
    LogIngestaoOut,
    MarcoHistoricoCreateIn,
    MidiaCreateIn,
    PartidaCuradoriaIn,
    RecordeCreateIn,
    SincronizarVerdazzoIn,
)
from app.schemas.publico import MarcoHistoricoOut, MidiaOut, RecordeOut
from ingestao.verdazzo import importar_anos_verdazzo
from ingestao.videos import sincronizar_videos_palmeiras
from ingestao.wikimedia import enriquecer_escudos_wikipedia

router = APIRouter(prefix="/api/admin", tags=["Admin"])


def _exigir_clube_por_slug(db: Session, slug: str) -> Clube:
    clube = db.scalar(select(Clube).where(Clube.slug == slug))
    if not clube:
        raise HTTPException(status_code=404, detail="Clube não encontrado.")
    return clube


@router.post("/login", response_model=LoginAdminOut)
def login_admin(
    payload: LoginAdminIn,
    request: Request,
    response: Response,
) -> LoginAdminOut:
    ip = request.client.host if request.client else "127.0.0.1"
    verificar_rate_limit_login(ip)
    if not verificar_senha_admin(payload.senha):
        registrar_falha_login(ip)
        raise HTTPException(status_code=401, detail="Senha administrativa inválida.")

    token = gerar_token_sessao()
    response.set_cookie(
        key="dossie_admin_token",
        value=token,
        httponly=True,
        samesite="lax",
    )
    return LoginAdminOut(access_token=token)


@router.post("/logout")
def logout_admin(response: Response) -> dict[str, str]:
    response.delete_cookie("dossie_admin_token")
    return {"status": "ok"}


@router.get("/me")
def me_admin(_: str = Depends(exigir_admin)) -> dict[str, bool]:
    return {"authenticated": True}


@router.get("/clubes", response_model=list[ClubeAdminOut])
def listar_clubes_admin(
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> list[ClubeAdminOut]:
    clubes = db.scalars(select(Clube).order_by(Clube.nome_curto.asc())).all()
    return [ClubeAdminOut.model_validate(c) for c in clubes]


@router.patch("/clubes/{clube_id}", response_model=ClubeAdminOut)
def atualizar_clube_admin(
    clube_id: int,
    payload: ClubeAdminUpdateIn,
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> ClubeAdminOut:
    clube = db.get(Clube, clube_id)
    if not clube:
        raise HTTPException(status_code=404, detail="Clube não encontrado.")

    for campo, valor in payload.model_dump(exclude_unset=True).items():
        setattr(clube, campo, valor)
    clube.curado_manual = True
    db.commit()
    db.refresh(clube)
    return ClubeAdminOut.model_validate(clube)


@router.post("/clubes/{slug}/marcos", response_model=MarcoHistoricoOut, status_code=201)
def criar_marco_historico(
    slug: str,
    payload: MarcoHistoricoCreateIn,
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> MarcoHistoricoOut:
    clube = _exigir_clube_por_slug(db, slug)
    marco = MarcoHistorico(
        clube_id=clube.id,
        ano=payload.ano,
        data_exata=payload.data_exata,
        titulo=payload.titulo,
        narrativa_markdown=payload.narrativa_markdown,
        imagem_url=payload.imagem_url,
        ordem=payload.ordem,
        curado_manual=True,
    )
    db.add(marco)
    db.commit()
    db.refresh(marco)
    return MarcoHistoricoOut.model_validate(marco)


@router.delete("/marcos/{marco_id}", status_code=204)
def remover_marco_historico(
    marco_id: int,
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> None:
    marco = db.get(MarcoHistorico, marco_id)
    if not marco:
        raise HTTPException(status_code=404, detail="Marco histórico não encontrado.")
    db.delete(marco)
    db.commit()


@router.post("/clubes/{slug}/recordes", response_model=RecordeOut, status_code=201)
def criar_recorde(
    slug: str,
    payload: RecordeCreateIn,
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> RecordeOut:
    clube = _exigir_clube_por_slug(db, slug)
    recorde = Recorde(
        clube_id=clube.id,
        categoria=payload.categoria,
        titulo=payload.titulo,
        valor_destaque=payload.valor_destaque,
        descricao=payload.descricao,
        partida_relacionada_id=payload.partida_relacionada_id,
        jogador_relacionado_id=payload.jogador_relacionado_id,
        curado_manual=True,
    )
    db.add(recorde)
    db.commit()
    db.refresh(recorde)
    return RecordeOut.model_validate(recorde)


@router.delete("/recordes/{recorde_id}", status_code=204)
def remover_recorde(
    recorde_id: int,
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> None:
    recorde = db.get(Recorde, recorde_id)
    if not recorde:
        raise HTTPException(status_code=404, detail="Recorde não encontrado.")
    db.delete(recorde)
    db.commit()


@router.patch("/partidas/{partida_id}")
def curar_partida(
    partida_id: int,
    payload: PartidaCuradoriaIn,
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    partida = db.get(Partida, partida_id)
    if not partida:
        raise HTTPException(status_code=404, detail="Partida não encontrada.")
    for campo, valor in payload.model_dump(exclude_unset=True).items():
        setattr(partida, campo, valor)
    partida.curado_manual = True
    db.commit()
    return {"id": partida.id, "curado_manual": partida.curado_manual}


@router.post("/partidas/{partida_id}/midias", response_model=MidiaOut, status_code=201)
def adicionar_midia_partida(
    partida_id: int,
    payload: MidiaCreateIn,
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> MidiaOut:
    partida = db.get(Partida, partida_id)
    if not partida:
        raise HTTPException(status_code=404, detail="Partida não encontrada.")
    midia = Midia(
        entidade_tipo="partida",
        entidade_id=partida.id,
        tipo=payload.tipo,
        provedor=payload.provedor,
        url_ou_embed=payload.url_ou_embed,
        titulo=payload.titulo,
        curado_manual=True,
    )
    db.add(midia)
    db.commit()
    db.refresh(midia)
    return MidiaOut.model_validate(midia)


@router.delete("/midias/{midia_id}", status_code=204)
def remover_midia(
    midia_id: int,
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> None:
    midia = db.get(Midia, midia_id)
    if not midia:
        raise HTTPException(status_code=404, detail="Mídia não encontrada.")
    db.delete(midia)
    db.commit()


@router.post("/ingestao/wikimedia")
def executar_ingestao_wikimedia(
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    resumo = enriquecer_escudos_wikipedia(db)
    return {"atualizados": resumo.atualizados}


@router.post("/ingestao/verdazzo")
def executar_ingestao_verdazzo(
    payload: SincronizarVerdazzoIn,
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    if payload.ano_fim < payload.ano_inicio:
        raise HTTPException(status_code=400, detail="ano_fim deve ser >= ano_inicio.")
    resumo = importar_anos_verdazzo(
        db,
        ano_inicio=payload.ano_inicio,
        ano_fim=payload.ano_fim,
    )
    return {
        "inseridos": resumo.inseridos,
        "atualizados": resumo.atualizados,
        "ignorados_curados": resumo.ignorados_curados,
    }


@router.post("/ingestao/videos")
def executar_ingestao_videos(
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    resumo = sincronizar_videos_palmeiras(db, limite_verdazzo=30)
    return {"inseridos": resumo.inseridos}


@router.get("/ingestao/logs", response_model=list[LogIngestaoOut])
def listar_logs_ingestao(
    _: str = Depends(exigir_admin),
    db: Session = Depends(get_db),
) -> list[LogIngestaoOut]:
    logs = db.scalars(
        select(LogIngestao)
        .order_by(LogIngestao.executado_em.desc(), LogIngestao.id.desc())
        .limit(30)
    ).all()
    return [LogIngestaoOut.model_validate(log) for log in logs]
