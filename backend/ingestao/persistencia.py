from dataclasses import dataclass
from datetime import date, time
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entidades import (
    Clube,
    ClubeApelido,
    Competicao,
    Conquista,
    EdicaoCompeticao,
    Estadio,
    Jogador,
    LogIngestao,
    MarcoHistorico,
    ParticipacaoPartida,
    Partida,
    PessoaClube,
    Recorde,
)
from ingestao.normalizador import gerar_slug, normalizar_nome_entidade

ResultadoUpsert = Literal["inserido", "atualizado", "ignorado_curado"]


@dataclass
class ResumoIngestao:
    inseridos: int = 0
    atualizados: int = 0
    ignorados_curados: int = 0

    def somar(self, resultado: ResultadoUpsert) -> None:
        if resultado == "inserido":
            self.inseridos += 1
        elif resultado == "atualizado":
            self.atualizados += 1
        else:
            self.ignorados_curados += 1


def resolver_ou_criar_estadio(
    db: Session,
    nome: str | None,
    cidade: str | None = None,
    pais: str | None = None,
) -> Estadio | None:
    """Busca um estádio pelo nome normalizado ou cria um novo registro."""
    if not nome or not nome.strip():
        return None
    nome_limpo = normalizar_nome_entidade(nome)
    existente = db.scalar(select(Estadio).where(Estadio.nome == nome_limpo))
    if existente:
        return existente
    estadio = Estadio(nome=nome_limpo, cidade=cidade, pais=pais)
    db.add(estadio)
    db.flush()
    return estadio


def resolver_ou_criar_clube(
    db: Session,
    nome: str,
    *,
    fonte: str | None = None,
    codigo_externo: str | None = None,
    pais: str = "Brasil",
    escudo_url: str | None = None,
) -> Clube:
    """Resolve um clube por código externo, apelido histórico ou slug, evitando duplicidades."""
    nome_limpo = normalizar_nome_entidade(nome)
    if fonte and codigo_externo:
        apelido_ext = db.scalar(
            select(ClubeApelido).where(
                ClubeApelido.fonte == fonte,
                ClubeApelido.codigo_externo == str(codigo_externo),
            )
        )
        if apelido_ext:
            return apelido_ext.clube

    apelido = db.scalar(
        select(ClubeApelido).where(ClubeApelido.nome_alternativo == nome_limpo)
    )
    if apelido:
        return apelido.clube

    slug = gerar_slug(nome_limpo)
    clube = db.scalar(select(Clube).where(Clube.slug == slug))
    if not clube:
        clube = Clube(
            slug=slug,
            nome=nome_limpo,
            nome_curto=nome_limpo,
            pais=pais,
            escudo_url=escudo_url,
        )
        db.add(clube)
        db.flush()

    if fonte and codigo_externo:
        vinculo = db.scalar(
            select(ClubeApelido).where(
                ClubeApelido.clube_id == clube.id,
                ClubeApelido.nome_alternativo == nome_limpo,
            )
        )
        if not vinculo:
            db.add(
                ClubeApelido(
                    clube_id=clube.id,
                    nome_alternativo=nome_limpo,
                    fonte=fonte,
                    codigo_externo=str(codigo_externo),
                )
            )
            db.flush()

    return clube


def resolver_ou_criar_edicao(
    db: Session,
    *,
    nome_competicao: str,
    temporada: str,
    categoria: str = "liga",
    ambito: str = "nacional",
    oficial: bool = True,
) -> EdicaoCompeticao:
    """Resolve ou cria uma competição e sua edição para a temporada informada."""
    nome_limpo = normalizar_nome_entidade(nome_competicao)
    slug = gerar_slug(nome_limpo)
    competicao = db.scalar(select(Competicao).where(Competicao.slug == slug))
    if not competicao:
        competicao = Competicao(
            slug=slug,
            nome=nome_limpo,
            categoria=categoria,
            ambito=ambito,
            oficial=oficial,
        )
        db.add(competicao)
        db.flush()

    edicao = db.scalar(
        select(EdicaoCompeticao).where(
            EdicaoCompeticao.competicao_id == competicao.id,
            EdicaoCompeticao.temporada == str(temporada),
        )
    )
    if not edicao:
        edicao = EdicaoCompeticao(
            competicao_id=competicao.id,
            temporada=str(temporada),
            nome_exibicao=f"{nome_limpo} {temporada}",
        )
        db.add(edicao)
        db.flush()
    return edicao


def upsert_partida(
    db: Session,
    *,
    edicao_id: int,
    data_partida: date,
    hora_partida: time | None,
    estadio_id: int | None,
    mandante_id: int,
    visitante_id: int,
    gols_mandante: int | None,
    gols_visitante: int | None,
    penaltis_mandante: int | None = None,
    penaltis_visitante: int | None = None,
    status: str = "finalizada",
    publico: int | None = None,
    fonte_origem: str,
    fonte_id_externo: str | None = None,
) -> ResultadoUpsert:
    """Insere ou atualiza partida, nunca sobrescrevendo registros com curado_manual=True."""
    existente: Partida | None = None
    if fonte_id_externo is not None:
        existente = db.scalar(
            select(Partida).where(
                Partida.fonte_origem == fonte_origem,
                Partida.fonte_id_externo == str(fonte_id_externo),
            )
        )
    if existente is None:
        existente = db.scalar(
            select(Partida).where(
                Partida.edicao_id == edicao_id,
                Partida.data_partida == data_partida,
                Partida.mandante_id == mandante_id,
                Partida.visitante_id == visitante_id,
            )
        )

    if existente is not None:
        if existente.curado_manual:
            return "ignorado_curado"
        existente.hora_partida = hora_partida
        existente.estadio_id = estadio_id
        existente.gols_mandante = gols_mandante
        existente.gols_visitante = gols_visitante
        existente.penaltis_mandante = penaltis_mandante
        existente.penaltis_visitante = penaltis_visitante
        existente.status = status
        existente.publico = publico
        db.flush()
        return "atualizado"

    nova = Partida(
        edicao_id=edicao_id,
        data_partida=data_partida,
        hora_partida=hora_partida,
        estadio_id=estadio_id,
        mandante_id=mandante_id,
        visitante_id=visitante_id,
        gols_mandante=gols_mandante,
        gols_visitante=gols_visitante,
        penaltis_mandante=penaltis_mandante,
        penaltis_visitante=penaltis_visitante,
        status=status,
        publico=publico,
        fonte_origem=fonte_origem,
        fonte_id_externo=str(fonte_id_externo) if fonte_id_externo is not None else None,
        curado_manual=False,
    )
    db.add(nova)
    db.flush()
    return "inserido"


def upsert_conquista(
    db: Session,
    *,
    clube_id: int,
    competicao_id: int,
    edicao_id: int | None,
    ano: int,
    titulo_exibicao: str,
    invicto: bool = False,
    tecnico_nome: str | None = None,
) -> ResultadoUpsert:
    """Insere ou atualiza conquista, respeitando registros com curado_manual=True."""
    existente = db.scalar(
        select(Conquista).where(
            Conquista.clube_id == clube_id,
            Conquista.competicao_id == competicao_id,
            Conquista.ano == ano,
        )
    )
    if existente is not None:
        if existente.curado_manual:
            return "ignorado_curado"
        existente.edicao_id = edicao_id
        existente.titulo_exibicao = titulo_exibicao
        existente.invicto = invicto
        existente.tecnico_nome = tecnico_nome
        db.flush()
        return "atualizado"

    db.add(
        Conquista(
            clube_id=clube_id,
            competicao_id=competicao_id,
            edicao_id=edicao_id,
            ano=ano,
            titulo_exibicao=titulo_exibicao,
            invicto=invicto,
            tecnico_nome=tecnico_nome,
            curado_manual=False,
        )
    )
    db.flush()
    return "inserido"


def upsert_marco_historico(
    db: Session,
    *,
    clube_id: int,
    ano: int,
    data_exata: date | None,
    titulo: str,
    narrativa_markdown: str,
    ordem: int = 0,
) -> ResultadoUpsert:
    """Insere ou atualiza marco histórico sem sobrescrever registros com curado_manual=True."""
    existente = db.scalar(
        select(MarcoHistorico).where(
            MarcoHistorico.clube_id == clube_id,
            MarcoHistorico.ano == ano,
            MarcoHistorico.titulo == titulo,
        )
    )
    if existente is not None:
        if existente.curado_manual:
            return "ignorado_curado"
        existente.data_exata = data_exata
        existente.narrativa_markdown = narrativa_markdown
        existente.ordem = ordem
        db.flush()
        return "atualizado"

    db.add(
        MarcoHistorico(
            clube_id=clube_id,
            ano=ano,
            data_exata=data_exata,
            titulo=titulo,
            narrativa_markdown=narrativa_markdown,
            ordem=ordem,
            curado_manual=False,
        )
    )
    db.flush()
    return "inserido"


def upsert_recorde(
    db: Session,
    *,
    clube_id: int,
    categoria: str,
    titulo: str,
    valor_destaque: str,
    descricao: str | None = None,
) -> ResultadoUpsert:
    """Insere ou atualiza recorde sem sobrescrever registros com curado_manual=True."""
    existente = db.scalar(
        select(Recorde).where(
            Recorde.clube_id == clube_id,
            Recorde.titulo == titulo,
        )
    )
    if existente is not None:
        if existente.curado_manual:
            return "ignorado_curado"
        existente.categoria = categoria
        existente.valor_destaque = valor_destaque
        existente.descricao = descricao
        db.flush()
        return "atualizado"

    db.add(
        Recorde(
            clube_id=clube_id,
            categoria=categoria,
            titulo=titulo,
            valor_destaque=valor_destaque,
            descricao=descricao,
            curado_manual=False,
        )
    )
    db.flush()
    return "inserido"


def resolver_ou_criar_jogador(
    db: Session,
    *,
    nome: str,
    posicao: str | None = None,
    nacionalidade: str | None = "Brasil",
) -> Jogador:
    """Resolve um jogador pelo slug do nome ou cria um novo registro."""
    nome_limpo = normalizar_nome_entidade(nome)
    slug = gerar_slug(nome_limpo)
    jogador = db.scalar(select(Jogador).where(Jogador.slug == slug))
    if jogador:
        return jogador
    jogador = Jogador(
        slug=slug,
        nome=nome_limpo,
        posicao=posicao,
        nacionalidade=nacionalidade,
        curado_manual=False,
    )
    db.add(jogador)
    db.flush()
    return jogador


def upsert_participacao_partida(
    db: Session,
    *,
    partida_id: int,
    jogador_id: int,
    clube_id: int,
    gols: int = 0,
    assistencias: int = 0,
    titular: bool = True,
) -> ResultadoUpsert:
    """Insere ou atualiza participação de jogador em uma partida de forma idempotente."""
    existente = db.scalar(
        select(ParticipacaoPartida).where(
            ParticipacaoPartida.partida_id == partida_id,
            ParticipacaoPartida.jogador_id == jogador_id,
            ParticipacaoPartida.clube_id == clube_id,
        )
    )
    if existente is not None:
        existente.gols = gols
        existente.assistencias = assistencias
        existente.titular = titular
        db.flush()
        return "atualizado"

    db.add(
        ParticipacaoPartida(
            partida_id=partida_id,
            jogador_id=jogador_id,
            clube_id=clube_id,
            gols=gols,
            assistencias=assistencias,
            titular=titular,
        )
    )
    db.flush()
    return "inserido"


def upsert_pessoa_clube(
    db: Session,
    *,
    clube_id: int,
    nome: str,
    papel: str,
    periodo_texto: str | None = None,
    titulos_total: int = 0,
    jogos: int = 0,
    vitorias: int = 0,
    empates: int = 0,
    derrotas: int = 0,
    gols_pro: int = 0,
    gols_contra: int = 0,
    observacoes: str | None = None,
) -> ResultadoUpsert:
    """Insere ou atualiza treinador/presidente/diretor, respeitando curado_manual=True."""
    nome_limpo = normalizar_nome_entidade(nome)
    slug = gerar_slug(nome_limpo)
    existente = db.scalar(
        select(PessoaClube).where(
            PessoaClube.clube_id == clube_id,
            PessoaClube.slug == slug,
            PessoaClube.papel == papel,
        )
    )
    if existente is not None:
        if existente.curado_manual:
            return "ignorado_curado"
        existente.nome = nome_limpo
        if periodo_texto is not None:
            existente.periodo_texto = periodo_texto
        existente.titulos_total = titulos_total
        existente.jogos = jogos
        existente.vitorias = vitorias
        existente.empates = empates
        existente.derrotas = derrotas
        existente.gols_pro = gols_pro
        existente.gols_contra = gols_contra
        if observacoes is not None:
            existente.observacoes = observacoes
        db.flush()
        return "atualizado"

    db.add(
        PessoaClube(
            clube_id=clube_id,
            slug=slug,
            nome=nome_limpo,
            papel=papel,
            periodo_texto=periodo_texto,
            titulos_total=titulos_total,
            jogos=jogos,
            vitorias=vitorias,
            empates=empates,
            derrotas=derrotas,
            gols_pro=gols_pro,
            gols_contra=gols_contra,
            observacoes=observacoes,
            curado_manual=False,
        )
    )
    db.flush()
    return "inserido"


def registrar_log_ingestao(
    db: Session,
    *,
    fonte: str,
    status: str,
    resumo: ResumoIngestao,
    detalhes: str | None = None,
) -> LogIngestao:
    """Registra o resultado consolidado de uma execução de ingestão."""
    log = LogIngestao(
        fonte=fonte,
        status=status,
        inseridos=resumo.inseridos,
        atualizados=resumo.atualizados,
        ignorados_curados=resumo.ignorados_curados,
        detalhes=detalhes,
    )
    db.add(log)
    db.flush()
    return log
