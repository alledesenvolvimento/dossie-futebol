from collections import defaultdict
from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, aliased

from app.models.entidades import (
    Clube,
    Competicao,
    Conquista,
    EdicaoCompeticao,
    Estadio,
    Jogador,
    MarcoHistorico,
    Midia,
    ParticipacaoPartida,
    Partida,
    PessoaClube,
    Recorde,
)
from app.schemas.publico import (
    AdversarioResumoOut,
    ClubeResumoOut,
    ConquistaOut,
    DashboardAnoOut,
    DashboardCategoriaOut,
    DashboardClubeOut,
    DashboardMandoOut,
    EscalacaoItemOut,
    EstatisticasClubeOut,
    JogadorFichaOut,
    JogadorParticipacaoRecenteOut,
    JogadorResumoOut,
    MarcoHistoricoOut,
    MidiaOut,
    PartidaItemOut,
    PartidaListaOut,
    PessoaClubeOut,
    RecordeOut,
    TorneioResumoOut,
)


def _calcular_aproveitamento(jogos: int, vitorias: int, empates: int) -> float:
    if jogos <= 0:
        return 0.0
    return round(((vitorias * 3 + empates) / (jogos * 3)) * 100, 2)


def _calcular_idade(nascimento: date | None) -> int | None:
    if not nascimento:
        return None
    hoje = date.today()
    return hoje.year - nascimento.year - (
        (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
    )


def obter_clube_por_slug(db: Session, slug: str) -> Clube | None:
    return db.scalar(select(Clube).where(Clube.slug == slug, Clube.ativo_no_portal.is_(True)))


def calcular_estatisticas_clube(
    db: Session,
    clube_id: int,
    *,
    oficial: bool | None = None,
    temporada: str | None = None,
) -> EstatisticasClubeOut:
    """Calcula números agregados do clube (oficiais, amistosos ou todos)."""
    stmt = (
        select(
            Partida.mandante_id,
            Partida.visitante_id,
            Partida.gols_mandante,
            Partida.gols_visitante,
        )
        .join(EdicaoCompeticao, Partida.edicao_id == EdicaoCompeticao.id)
        .join(Competicao, EdicaoCompeticao.competicao_id == Competicao.id)
        .where(
            or_(Partida.mandante_id == clube_id, Partida.visitante_id == clube_id),
            Partida.status == "finalizada",
            Partida.gols_mandante.is_not(None),
            Partida.gols_visitante.is_not(None),
        )
    )
    if oficial is not None:
        stmt = stmt.where(Competicao.oficial.is_(oficial))
    if temporada is not None:
        stmt = stmt.where(EdicaoCompeticao.temporada == temporada)

    rows = db.execute(stmt).all()
    jogos = vitorias = empates = derrotas = gols_pro = gols_contra = 0

    for mandante_id, _, gm, gv in rows:
        jogos += 1
        eh_mandante = mandante_id == clube_id
        gp = gm if eh_mandante else gv
        gc = gv if eh_mandante else gm
        gols_pro += gp
        gols_contra += gc
        if gp > gc:
            vitorias += 1
        elif gp == gc:
            empates += 1
        else:
            derrotas += 1

    titulos_stmt = (
        select(func.count())
        .select_from(Conquista)
        .join(Competicao, Conquista.competicao_id == Competicao.id)
        .where(Conquista.clube_id == clube_id)
    )
    if oficial is not None:
        titulos_stmt = titulos_stmt.where(Competicao.oficial.is_(oficial))
    if temporada is not None and temporada.isdigit():
        titulos_stmt = titulos_stmt.where(Conquista.ano == int(temporada))

    titulos_total = db.scalar(titulos_stmt) or 0

    return EstatisticasClubeOut(
        jogos=jogos,
        vitorias=vitorias,
        empates=empates,
        derrotas=derrotas,
        gols_pro=gols_pro,
        gols_contra=gols_contra,
        saldo_gols=gols_pro - gols_contra,
        aproveitamento_pct=_calcular_aproveitamento(jogos, vitorias, empates),
        titulos_total=titulos_total,
    )


def montar_resumo_clube(
    db: Session,
    clube: Clube,
    *,
    oficial: bool | None = None,
    temporada: str | None = None,
) -> ClubeResumoOut:
    stats = calcular_estatisticas_clube(db, clube.id, oficial=oficial, temporada=temporada)
    return ClubeResumoOut(
        id=clube.id,
        slug=clube.slug,
        nome=clube.nome,
        nome_curto=clube.nome_curto,
        sigla=clube.sigla,
        pais=clube.pais,
        cidade=clube.cidade,
        fundacao_data=clube.fundacao_data,
        escudo_url=clube.escudo_url,
        resumo_historia=clube.resumo_historia,
        estatisticas=stats,
    )


def _carregar_midias_por_partidas(db: Session, partida_ids: list[int]) -> dict[int, list[MidiaOut]]:
    if not partida_ids:
        return {}
    rows = db.scalars(
        select(Midia).where(
            Midia.entidade_tipo == "partida",
            Midia.entidade_id.in_(partida_ids),
        )
    ).all()
    mapa: dict[int, list[MidiaOut]] = defaultdict(list)
    for m in rows:
        mapa[m.entidade_id].append(MidiaOut.model_validate(m))
    return mapa


def listar_partidas_clube(
    db: Session,
    clube_id: int,
    *,
    oficial: bool | None = None,
    temporada: str | None = None,
    categoria: str | None = None,
    competicao_id: int | None = None,
    adversario_slug: str | None = None,
    mando: str | None = None,
    busca: str | None = None,
    apenas_finalizadas: bool = True,
    pagina: int = 1,
    tamanho_pagina: int = 20,
) -> PartidaListaOut:
    mandante = aliased(Clube)
    visitante = aliased(Clube)

    base_stmt = (
        select(
            Partida,
            Competicao.nome.label("competicao_nome"),
            Competicao.oficial.label("competicao_oficial"),
            Competicao.categoria.label("categoria"),
            EdicaoCompeticao.temporada.label("temporada"),
            Estadio.nome.label("estadio_nome"),
            mandante.nome_curto.label("mandante_nome"),
            mandante.slug.label("mandante_slug"),
            mandante.escudo_url.label("mandante_escudo_url"),
            visitante.nome_curto.label("visitante_nome"),
            visitante.slug.label("visitante_slug"),
            visitante.escudo_url.label("visitante_escudo_url"),
        )
        .join(EdicaoCompeticao, Partida.edicao_id == EdicaoCompeticao.id)
        .join(Competicao, EdicaoCompeticao.competicao_id == Competicao.id)
        .join(mandante, Partida.mandante_id == mandante.id)
        .join(visitante, Partida.visitante_id == visitante.id)
        .outerjoin(Estadio, Partida.estadio_id == Estadio.id)
    )

    if mando == "casa":
        base_stmt = base_stmt.where(Partida.mandante_id == clube_id)
    elif mando == "fora":
        base_stmt = base_stmt.where(Partida.visitante_id == clube_id)
    else:
        base_stmt = base_stmt.where(
            or_(Partida.mandante_id == clube_id, Partida.visitante_id == clube_id)
        )

    if oficial is not None:
        base_stmt = base_stmt.where(Competicao.oficial.is_(oficial))
    if apenas_finalizadas:
        base_stmt = base_stmt.where(
            Partida.status == "finalizada",
            Partida.gols_mandante.is_not(None),
            Partida.gols_visitante.is_not(None),
        )
    if temporada:
        base_stmt = base_stmt.where(EdicaoCompeticao.temporada == temporada)
    if categoria:
        base_stmt = base_stmt.where(Competicao.categoria == categoria)
    if competicao_id is not None:
        base_stmt = base_stmt.where(Competicao.id == competicao_id)
    if adversario_slug:
        base_stmt = base_stmt.where(
            or_(
                (Partida.mandante_id == clube_id) & (visitante.slug == adversario_slug),
                (Partida.visitante_id == clube_id) & (mandante.slug == adversario_slug),
            )
        )
    if busca:
        termo = f"%{busca.strip()}%"
        base_stmt = base_stmt.where(
            or_(
                mandante.nome.ilike(termo),
                visitante.nome.ilike(termo),
                Competicao.nome.ilike(termo),
                Estadio.nome.ilike(termo),
            )
        )

    total = db.scalar(select(func.count()).select_from(base_stmt.subquery())) or 0
    offset = (pagina - 1) * tamanho_pagina
    rows = db.execute(
        base_stmt.order_by(Partida.data_partida.desc(), Partida.id.desc())
        .offset(offset)
        .limit(tamanho_pagina)
    ).all()

    partida_ids = [row.Partida.id for row in rows]
    midias_map = _carregar_midias_por_partidas(db, partida_ids)

    items = [
        PartidaItemOut(
            id=row.Partida.id,
            data_partida=row.Partida.data_partida,
            hora_partida=row.Partida.hora_partida,
            competicao_nome=row.competicao_nome,
            competicao_oficial=row.competicao_oficial,
            categoria=row.categoria,
            temporada=row.temporada,
            estadio_nome=row.estadio_nome,
            mandante_id=row.Partida.mandante_id,
            mandante_nome=row.mandante_nome,
            mandante_slug=row.mandante_slug,
            mandante_escudo_url=row.mandante_escudo_url,
            visitante_id=row.Partida.visitante_id,
            visitante_nome=row.visitante_nome,
            visitante_slug=row.visitante_slug,
            visitante_escudo_url=row.visitante_escudo_url,
            gols_mandante=row.Partida.gols_mandante,
            gols_visitante=row.Partida.gols_visitante,
            penaltis_mandante=row.Partida.penaltis_mandante,
            penaltis_visitante=row.Partida.penaltis_visitante,
            status=row.Partida.status,
            publico=row.Partida.publico,
            observacoes_curadas=row.Partida.observacoes_curadas,
            midias=midias_map.get(row.Partida.id, []),
        )
        for row in rows
    ]

    return PartidaListaOut(
        items=items,
        total=total,
        pagina=pagina,
        tamanho_pagina=tamanho_pagina,
    )


def obter_detalhe_partida(db: Session, partida_id: int) -> PartidaItemOut | None:
    mandante = aliased(Clube)
    visitante = aliased(Clube)
    row = db.execute(
        select(
            Partida,
            Competicao.nome.label("competicao_nome"),
            Competicao.oficial.label("competicao_oficial"),
            Competicao.categoria.label("categoria"),
            EdicaoCompeticao.temporada.label("temporada"),
            Estadio.nome.label("estadio_nome"),
            mandante.nome_curto.label("mandante_nome"),
            mandante.slug.label("mandante_slug"),
            mandante.escudo_url.label("mandante_escudo_url"),
            visitante.nome_curto.label("visitante_nome"),
            visitante.slug.label("visitante_slug"),
            visitante.escudo_url.label("visitante_escudo_url"),
        )
        .join(EdicaoCompeticao, Partida.edicao_id == EdicaoCompeticao.id)
        .join(Competicao, EdicaoCompeticao.competicao_id == Competicao.id)
        .join(mandante, Partida.mandante_id == mandante.id)
        .join(visitante, Partida.visitante_id == visitante.id)
        .outerjoin(Estadio, Partida.estadio_id == Estadio.id)
        .where(Partida.id == partida_id)
    ).first()
    if not row:
        return None
    midias_map = _carregar_midias_por_partidas(db, [partida_id])
    escalacao_rows = db.execute(
        select(ParticipacaoPartida, Jogador)
        .join(Jogador, ParticipacaoPartida.jogador_id == Jogador.id)
        .where(ParticipacaoPartida.partida_id == partida_id)
        .order_by(
            ParticipacaoPartida.titular.desc(),
            ParticipacaoPartida.gols.desc(),
            Jogador.nome.asc(),
        )
    ).all()
    escalacao = [
        EscalacaoItemOut(
            jogador_id=jog.id,
            jogador_slug=jog.slug,
            jogador_nome=jog.nome,
            foto_url=jog.foto_url,
            titular=part.titular,
            gols=part.gols,
            assistencias=part.assistencias,
            cartoes_amarelos=part.cartoes_amarelos,
            cartao_vermelho=part.cartao_vermelho,
        )
        for part, jog in escalacao_rows
    ]
    return PartidaItemOut(
        id=row.Partida.id,
        data_partida=row.Partida.data_partida,
        hora_partida=row.Partida.hora_partida,
        competicao_nome=row.competicao_nome,
        competicao_oficial=row.competicao_oficial,
        categoria=row.categoria,
        temporada=row.temporada,
        estadio_nome=row.estadio_nome,
        mandante_id=row.Partida.mandante_id,
        mandante_nome=row.mandante_nome,
        mandante_slug=row.mandante_slug,
        mandante_escudo_url=row.mandante_escudo_url,
        visitante_id=row.Partida.visitante_id,
        visitante_nome=row.visitante_nome,
        visitante_slug=row.visitante_slug,
        visitante_escudo_url=row.visitante_escudo_url,
        gols_mandante=row.Partida.gols_mandante,
        gols_visitante=row.Partida.gols_visitante,
        penaltis_mandante=row.Partida.penaltis_mandante,
        penaltis_visitante=row.Partida.penaltis_visitante,
        status=row.Partida.status,
        publico=row.Partida.publico,
        observacoes_curadas=row.Partida.observacoes_curadas,
        midias=midias_map.get(partida_id, []),
        escalacao=escalacao,
    )


def listar_confrontos_diretos(
    db: Session, clube_id: int, *, oficial: bool | None = None
) -> list[AdversarioResumoOut]:
    mandante = aliased(Clube)
    visitante = aliased(Clube)

    stmt = (
        select(
            Partida.mandante_id,
            Partida.visitante_id,
            Partida.gols_mandante,
            Partida.gols_visitante,
            mandante.nome_curto.label("mandante_nome"),
            mandante.slug.label("mandante_slug"),
            mandante.escudo_url.label("mandante_escudo_url"),
            visitante.nome_curto.label("visitante_nome"),
            visitante.slug.label("visitante_slug"),
            visitante.escudo_url.label("visitante_escudo_url"),
        )
        .join(EdicaoCompeticao, Partida.edicao_id == EdicaoCompeticao.id)
        .join(Competicao, EdicaoCompeticao.competicao_id == Competicao.id)
        .join(mandante, Partida.mandante_id == mandante.id)
        .join(visitante, Partida.visitante_id == visitante.id)
        .where(
            or_(Partida.mandante_id == clube_id, Partida.visitante_id == clube_id),
            Partida.status == "finalizada",
            Partida.gols_mandante.is_not(None),
            Partida.gols_visitante.is_not(None),
        )
    )
    if oficial is not None:
        stmt = stmt.where(Competicao.oficial.is_(oficial))

    acumulado: dict[int, dict] = {}
    for row in db.execute(stmt).all():
        eh_mandante = row.mandante_id == clube_id
        adv_id = row.visitante_id if eh_mandante else row.mandante_id
        adv_nome = row.visitante_nome if eh_mandante else row.mandante_nome
        adv_slug = row.visitante_slug if eh_mandante else row.mandante_slug
        adv_escudo = row.visitante_escudo_url if eh_mandante else row.mandante_escudo_url
        gp = row.gols_mandante if eh_mandante else row.gols_visitante
        gc = row.gols_visitante if eh_mandante else row.gols_mandante

        bucket = acumulado.setdefault(
            adv_id,
            {
                "adversario_id": adv_id,
                "adversario_nome": adv_nome,
                "adversario_slug": adv_slug,
                "adversario_escudo_url": adv_escudo,
                "jogos": 0,
                "vitorias": 0,
                "empates": 0,
                "derrotas": 0,
                "gols_pro": 0,
                "gols_contra": 0,
            },
        )
        bucket["jogos"] += 1
        bucket["gols_pro"] += gp
        bucket["gols_contra"] += gc
        if gp > gc:
            bucket["vitorias"] += 1
        elif gp == gc:
            bucket["empates"] += 1
        else:
            bucket["derrotas"] += 1

    resultado = [
        AdversarioResumoOut(
            **b,
            saldo_gols=b["gols_pro"] - b["gols_contra"],
            aproveitamento_pct=_calcular_aproveitamento(b["jogos"], b["vitorias"], b["empates"]),
        )
        for b in acumulado.values()
    ]
    resultado.sort(key=lambda item: (-item.jogos, -item.vitorias, item.adversario_nome))
    return resultado


def listar_conquistas(
    db: Session, clube_id: int, *, oficial: bool | None = None
) -> list[ConquistaOut]:
    stmt = (
        select(Conquista, Competicao.nome, Competicao.categoria, Competicao.oficial)
        .join(Competicao, Conquista.competicao_id == Competicao.id)
        .where(Conquista.clube_id == clube_id)
        .order_by(Conquista.ano.desc(), Conquista.id.desc())
    )
    if oficial is not None:
        stmt = stmt.where(Competicao.oficial.is_(oficial))

    return [
        ConquistaOut(
            id=c.id,
            ano=c.ano,
            titulo_exibicao=c.titulo_exibicao,
            competicao_nome=comp_nome,
            categoria=categoria,
            oficial=comp_oficial,
            invicto=c.invicto,
            artilheiro_texto=c.artilheiro_texto,
            tecnico_nome=c.tecnico_nome,
            resumo_curado=c.resumo_curado,
        )
        for c, comp_nome, categoria, comp_oficial in db.execute(stmt).all()
    ]


def listar_recordes(
    db: Session, clube_id: int, *, categoria: str | None = None
) -> list[RecordeOut]:
    stmt = select(Recorde).where(Recorde.clube_id == clube_id).order_by(Recorde.id.asc())
    if categoria:
        stmt = stmt.where(Recorde.categoria == categoria)
    return [RecordeOut.model_validate(r) for r in db.scalars(stmt).all()]


def listar_marcos_historicos(db: Session, clube_id: int) -> list[MarcoHistoricoOut]:
    stmt = (
        select(MarcoHistorico)
        .where(MarcoHistorico.clube_id == clube_id)
        .order_by(MarcoHistorico.ano.asc(), MarcoHistorico.ordem.asc(), MarcoHistorico.id.asc())
    )
    return [MarcoHistoricoOut.model_validate(m) for m in db.scalars(stmt).all()]


def listar_jogadores_clube(
    db: Session,
    clube_id: int,
    *,
    temporada: str | None = None,
    busca: str | None = None,
) -> list[JogadorResumoOut]:
    """Lista jogadores históricos do clube ou a escalação/elenco de uma temporada específica."""
    if temporada:
        stmt = (
            select(
                Jogador.id,
                Jogador.slug,
                Jogador.nome,
                Jogador.posicao,
                Jogador.nacionalidade,
                Jogador.data_nascimento,
                Jogador.altura_cm,
                Jogador.peso_kg,
                Jogador.foto_url,
                ParticipacaoPartida.gols,
                ParticipacaoPartida.assistencias,
                Partida.mandante_id,
                Partida.gols_mandante,
                Partida.gols_visitante,
                Partida.status,
            )
            .join(ParticipacaoPartida, ParticipacaoPartida.jogador_id == Jogador.id)
            .join(Partida, ParticipacaoPartida.partida_id == Partida.id)
            .join(EdicaoCompeticao, Partida.edicao_id == EdicaoCompeticao.id)
            .where(
                ParticipacaoPartida.clube_id == clube_id,
                EdicaoCompeticao.temporada == temporada,
            )
        )
        if busca:
            stmt = stmt.where(Jogador.nome.ilike(f"%{busca.strip()}%"))

        titulos_ano = 0
        if temporada.isdigit():
            titulos_ano = (
                db.scalar(
                    select(func.count())
                    .select_from(Conquista)
                    .where(Conquista.clube_id == clube_id, Conquista.ano == int(temporada))
                )
                or 0
            )

        agregado: dict[int, dict] = {}
        for row in db.execute(stmt).all():
            b = agregado.setdefault(
                row.id,
                {
                    "id": row.id,
                    "slug": row.slug,
                    "nome": row.nome,
                    "posicao": row.posicao,
                    "nacionalidade": row.nacionalidade,
                    "idade": _calcular_idade(row.data_nascimento),
                    "altura_cm": row.altura_cm,
                    "peso_kg": row.peso_kg,
                    "foto_url": row.foto_url,
                    "jogos": 0,
                    "vitorias": 0,
                    "empates": 0,
                    "derrotas": 0,
                    "gols": 0,
                    "assistencias": 0,
                    "titulos": titulos_ano,
                },
            )
            b["jogos"] += 1
            b["gols"] += row.gols
            b["assistencias"] += row.assistencias
            if (
                row.status == "finalizada"
                and row.gols_mandante is not None
                and row.gols_visitante is not None
            ):
                eh_m = row.mandante_id == clube_id
                gp = row.gols_mandante if eh_m else row.gols_visitante
                gc = row.gols_visitante if eh_m else row.gols_mandante
                if gp > gc:
                    b["vitorias"] += 1
                elif gp == gc:
                    b["empates"] += 1
                else:
                    b["derrotas"] += 1

        lista_temp = [
            JogadorResumoOut(
                **b,
                aproveitamento_pct=_calcular_aproveitamento(
                    b["jogos"], b["vitorias"], b["empates"]
                ),
            )
            for b in agregado.values()
        ]
        lista_temp.sort(key=lambda item: (-item.jogos, -item.gols, item.nome))
        return lista_temp

    # Sem temporada: combina os totais históricos (quando disponíveis) com participações em partidas
    part_rows = db.execute(
        select(
            ParticipacaoPartida.jogador_id,
            func.count(ParticipacaoPartida.id).label("jogos"),
            func.coalesce(func.sum(ParticipacaoPartida.gols), 0).label("gols"),
            func.coalesce(func.sum(ParticipacaoPartida.assistencias), 0).label("assistencias"),
        )
        .where(ParticipacaoPartida.clube_id == clube_id)
        .group_by(ParticipacaoPartida.jogador_id)
    ).all()
    part_map = {r.jogador_id: r for r in part_rows}

    jogadores_stmt = select(Jogador)
    if busca:
        jogadores_stmt = jogadores_stmt.where(Jogador.nome.ilike(f"%{busca.strip()}%"))
    todos = db.scalars(jogadores_stmt).all()

    resultado: list[JogadorResumoOut] = []
    for j in todos:
        pr = part_map.get(j.id)
        if j.jogos_historico == 0 and pr is None:
            continue
        jogos = j.jogos_historico if j.jogos_historico > 0 else (pr.jogos if pr else 0)
        gols = j.gols_historico if j.jogos_historico > 0 else (pr.gols if pr else 0)
        assistencias = pr.assistencias if pr else 0
        resultado.append(
            JogadorResumoOut(
                id=j.id,
                slug=j.slug,
                nome=j.nome,
                posicao=j.posicao,
                nacionalidade=j.nacionalidade,
                idade=_calcular_idade(j.data_nascimento),
                altura_cm=j.altura_cm,
                peso_kg=j.peso_kg,
                foto_url=j.foto_url,
                jogos=jogos,
                vitorias=j.vitorias_historico,
                empates=j.empates_historico,
                derrotas=j.derrotas_historico,
                gols=gols,
                assistencias=assistencias,
                titulos=j.titulos_historico,
                aproveitamento_pct=_calcular_aproveitamento(
                    jogos, j.vitorias_historico, j.empates_historico
                ),
            )
        )

    resultado.sort(key=lambda item: (-item.jogos, -item.gols, item.nome))
    return resultado


def obter_ficha_jogador(db: Session, jogador_slug: str) -> JogadorFichaOut | None:
    """Retorna ficha técnica completa do jogador, temporadas e últimas partidas."""
    jogador = db.scalar(select(Jogador).where(Jogador.slug == jogador_slug))
    if not jogador:
        return None

    mandante = aliased(Clube)
    visitante = aliased(Clube)
    rows = db.execute(
        select(
            ParticipacaoPartida,
            Partida,
            EdicaoCompeticao.temporada,
            Competicao.nome.label("competicao_nome"),
            mandante.nome_curto.label("mandante_nome"),
            visitante.nome_curto.label("visitante_nome"),
        )
        .join(Partida, ParticipacaoPartida.partida_id == Partida.id)
        .join(EdicaoCompeticao, Partida.edicao_id == EdicaoCompeticao.id)
        .join(Competicao, EdicaoCompeticao.competicao_id == Competicao.id)
        .join(mandante, Partida.mandante_id == mandante.id)
        .join(visitante, Partida.visitante_id == visitante.id)
        .where(ParticipacaoPartida.jogador_id == jogador.id)
        .order_by(Partida.data_partida.desc(), Partida.id.desc())
    ).all()

    temporadas = sorted({r.temporada for r in rows}, reverse=True)
    jogos_part = len(rows)
    gols_part = sum(r.ParticipacaoPartida.gols for r in rows)
    assist_part = sum(r.ParticipacaoPartida.assistencias for r in rows)

    jogos = jogador.jogos_historico if jogador.jogos_historico > 0 else jogos_part
    gols = jogador.gols_historico if jogador.jogos_historico > 0 else gols_part

    ultimas = [
        JogadorParticipacaoRecenteOut(
            partida_id=r.Partida.id,
            data_partida=r.Partida.data_partida,
            temporada=r.temporada,
            competicao_nome=r.competicao_nome,
            mandante_nome=r.mandante_nome,
            visitante_nome=r.visitante_nome,
            gols_mandante=r.Partida.gols_mandante,
            gols_visitante=r.Partida.gols_visitante,
            gols=r.ParticipacaoPartida.gols,
            assistencias=r.ParticipacaoPartida.assistencias,
            cartoes_amarelos=r.ParticipacaoPartida.cartoes_amarelos,
            cartao_vermelho=r.ParticipacaoPartida.cartao_vermelho,
        )
        for r in rows[:25]
    ]

    return JogadorFichaOut(
        id=jogador.id,
        slug=jogador.slug,
        nome=jogador.nome,
        nome_completo=jogador.nome_completo,
        data_nascimento=jogador.data_nascimento,
        nacionalidade=jogador.nacionalidade,
        posicao=jogador.posicao,
        idade=_calcular_idade(jogador.data_nascimento),
        altura_cm=jogador.altura_cm,
        peso_kg=jogador.peso_kg,
        foto_url=jogador.foto_url,
        biografia_curada=jogador.biografia_curada,
        jogos=jogos,
        vitorias=jogador.vitorias_historico,
        empates=jogador.empates_historico,
        derrotas=jogador.derrotas_historico,
        gols=gols,
        assistencias=assist_part,
        titulos=jogador.titulos_historico,
        aproveitamento_pct=_calcular_aproveitamento(
            jogos, jogador.vitorias_historico, jogador.empates_historico
        ),
        temporadas=temporadas,
        ultimas_partidas=ultimas,
    )


def obter_dashboard_clube(
    db: Session,
    clube_id: int,
    *,
    oficial: bool | None = None,
    temporada: str | None = None,
) -> DashboardClubeOut:
    """Agrega séries para dashboards: evolução por ano, mando e categoria."""
    stmt = (
        select(
            Partida.mandante_id,
            Partida.gols_mandante,
            Partida.gols_visitante,
            EdicaoCompeticao.temporada,
            Competicao.categoria,
            Competicao.oficial,
        )
        .join(EdicaoCompeticao, Partida.edicao_id == EdicaoCompeticao.id)
        .join(Competicao, EdicaoCompeticao.competicao_id == Competicao.id)
        .where(
            or_(Partida.mandante_id == clube_id, Partida.visitante_id == clube_id),
            Partida.status == "finalizada",
            Partida.gols_mandante.is_not(None),
            Partida.gols_visitante.is_not(None),
        )
    )
    if oficial is not None:
        stmt = stmt.where(Competicao.oficial.is_(oficial))

    todas_rows = db.execute(stmt).all()
    temporadas_set = sorted({r.temporada for r in todas_rows}, reverse=True)

    por_ano_map: dict[str, dict] = {}
    por_mando_map: dict[str, dict] = {
        "Casa": {"jogos": 0, "vitorias": 0, "empates": 0, "derrotas": 0},
        "Fora": {"jogos": 0, "vitorias": 0, "empates": 0, "derrotas": 0},
    }
    por_cat_map: dict[tuple[str, bool], dict] = {}

    for row in todas_rows:
        eh_mandante = row.mandante_id == clube_id
        gp = row.gols_mandante if eh_mandante else row.gols_visitante
        gc = row.gols_visitante if eh_mandante else row.gols_mandante
        v = 1 if gp > gc else 0
        e = 1 if gp == gc else 0
        d = 1 if gp < gc else 0

        ano_b = por_ano_map.setdefault(
            row.temporada,
            {
                "temporada": row.temporada,
                "jogos": 0,
                "vitorias": 0,
                "empates": 0,
                "derrotas": 0,
                "gols_pro": 0,
                "gols_contra": 0,
            },
        )
        ano_b["jogos"] += 1
        ano_b["vitorias"] += v
        ano_b["empates"] += e
        ano_b["derrotas"] += d
        ano_b["gols_pro"] += gp
        ano_b["gols_contra"] += gc

        if temporada is not None and row.temporada != temporada:
            continue

        mando_chave = "Casa" if eh_mandante else "Fora"
        por_mando_map[mando_chave]["jogos"] += 1
        por_mando_map[mando_chave]["vitorias"] += v
        por_mando_map[mando_chave]["empates"] += e
        por_mando_map[mando_chave]["derrotas"] += d

        cat_b = por_cat_map.setdefault(
            (row.categoria, bool(row.oficial)),
            {
                "categoria": row.categoria,
                "oficial": bool(row.oficial),
                "jogos": 0,
                "vitorias": 0,
                "gols_pro": 0,
            },
        )
        cat_b["jogos"] += 1
        cat_b["vitorias"] += v
        cat_b["gols_pro"] += gp

    por_ano = [
        DashboardAnoOut(
            **b,
            aproveitamento_pct=_calcular_aproveitamento(b["jogos"], b["vitorias"], b["empates"]),
        )
        for _, b in sorted(por_ano_map.items(), key=lambda kv: kv[0], reverse=True)
    ]
    por_mando = [
        DashboardMandoOut(
            mando=mando_nome,
            **b,
            aproveitamento_pct=_calcular_aproveitamento(b["jogos"], b["vitorias"], b["empates"]),
        )
        for mando_nome, b in por_mando_map.items()
    ]
    por_categoria = [
        DashboardCategoriaOut(**b)
        for b in sorted(por_cat_map.values(), key=lambda item: -item["jogos"])
    ]

    return DashboardClubeOut(
        temporadas_disponiveis=temporadas_set,
        por_ano=por_ano,
        por_mando=por_mando,
        por_categoria=por_categoria,
    )


def listar_torneios_clube(
    db: Session,
    clube_id: int,
    *,
    oficial: bool | None = None,
    temporada: str | None = None,
) -> list[TorneioResumoOut]:
    """Classificação e retrospecto detalhado do clube agrupados por torneio/competição."""
    stmt = (
        select(
            Competicao.id,
            Competicao.nome,
            Competicao.categoria,
            Competicao.ambito,
            Competicao.oficial,
            Partida.mandante_id,
            Partida.gols_mandante,
            Partida.gols_visitante,
        )
        .join(EdicaoCompeticao, Partida.edicao_id == EdicaoCompeticao.id)
        .join(Competicao, EdicaoCompeticao.competicao_id == Competicao.id)
        .where(
            or_(Partida.mandante_id == clube_id, Partida.visitante_id == clube_id),
            Partida.status == "finalizada",
            Partida.gols_mandante.is_not(None),
            Partida.gols_visitante.is_not(None),
        )
    )
    if oficial is not None:
        stmt = stmt.where(Competicao.oficial.is_(oficial))
    if temporada:
        stmt = stmt.where(EdicaoCompeticao.temporada == temporada)

    titulos_rows = db.execute(
        select(Conquista.competicao_id, func.count(Conquista.id))
        .where(Conquista.clube_id == clube_id)
        .group_by(Conquista.competicao_id)
    ).all()
    titulos_map = {comp_id: qtd for comp_id, qtd in titulos_rows}

    acumulado: dict[int, dict] = {}
    for comp_id, comp_nome, cat, amb, is_of, mand_id, gm, gv in db.execute(stmt).all():
        eh_mandante = mand_id == clube_id
        gp = gm if eh_mandante else gv
        gc = gv if eh_mandante else gm
        b = acumulado.setdefault(
            comp_id,
            {
                "competicao_id": comp_id,
                "competicao_nome": comp_nome,
                "categoria": cat,
                "ambito": amb,
                "oficial": bool(is_of),
                "jogos": 0,
                "vitorias": 0,
                "empates": 0,
                "derrotas": 0,
                "gols_pro": 0,
                "gols_contra": 0,
                "titulos": titulos_map.get(comp_id, 0),
            },
        )
        b["jogos"] += 1
        b["gols_pro"] += gp
        b["gols_contra"] += gc
        if gp > gc:
            b["vitorias"] += 1
        elif gp == gc:
            b["empates"] += 1
        else:
            b["derrotas"] += 1

    resultado = [
        TorneioResumoOut(
            **b,
            saldo_gols=b["gols_pro"] - b["gols_contra"],
            aproveitamento_pct=_calcular_aproveitamento(b["jogos"], b["vitorias"], b["empates"]),
        )
        for b in acumulado.values()
    ]
    resultado.sort(key=lambda t: (-t.jogos, -t.vitorias, t.competicao_nome))
    return resultado


def listar_pessoas_clube(
    db: Session,
    clube_id: int,
    *,
    papel: str | None = None,
) -> list[PessoaClubeOut]:
    """Lista treinadores, presidentes e diretores com suas estatísticas no clube."""
    stmt = select(PessoaClube).where(PessoaClube.clube_id == clube_id)
    if papel:
        stmt = stmt.where(PessoaClube.papel == papel)
    stmt = stmt.order_by(
        PessoaClube.jogos.desc(),
        PessoaClube.titulos_total.desc(),
        PessoaClube.nome.asc(),
    )
    pessoas = db.scalars(stmt).all()
    return [
        PessoaClubeOut(
            id=p.id,
            slug=p.slug,
            nome=p.nome,
            papel=p.papel,
            periodo_texto=p.periodo_texto,
            titulos_total=p.titulos_total,
            jogos=p.jogos,
            vitorias=p.vitorias,
            empates=p.empates,
            derrotas=p.derrotas,
            gols_pro=p.gols_pro,
            gols_contra=p.gols_contra,
            saldo_gols=p.gols_pro - p.gols_contra,
            aproveitamento_pct=_calcular_aproveitamento(p.jogos, p.vitorias, p.empates),
            observacoes=p.observacoes,
        )
        for p in pessoas
    ]
