import json
from datetime import date, time
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entidades import Partida
from ingestao.persistencia import (
    ResumoIngestao,
    registrar_log_ingestao,
    resolver_ou_criar_clube,
    resolver_ou_criar_edicao,
    resolver_ou_criar_estadio,
    resolver_ou_criar_jogador,
    upsert_conquista,
    upsert_marco_historico,
    upsert_participacao_partida,
    upsert_partida,
    upsert_pessoa_clube,
    upsert_recorde,
)
from ingestao.seed_palmeiras import garantir_seed_palmeiras


def _parse_hora(valor: str | None) -> time | None:
    if not valor:
        return None
    return time.fromisoformat(valor)


def importar_arquivo_historico(
    db: Session,
    caminho: Path,
    fonte_origem: str = "historico_json",
) -> ResumoIngestao:
    """Importa partidas e conquistas de um arquivo JSON estruturado de forma idempotente."""
    garantir_seed_palmeiras(db)
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    resumo = ResumoIngestao()

    for item in dados.get("partidas", []):
        comp = item["competicao"]
        edicao = resolver_ou_criar_edicao(
            db,
            nome_competicao=comp["nome"],
            temporada=str(item["temporada"]),
            categoria=comp.get("categoria", "liga"),
            ambito=comp.get("ambito", "nacional"),
            oficial=bool(comp.get("oficial", True)),
        )
        mandante = resolver_ou_criar_clube(db, item["mandante"])
        visitante = resolver_ou_criar_clube(db, item["visitante"])
        estadio = resolver_ou_criar_estadio(
            db,
            item.get("estadio"),
            cidade=item.get("cidade"),
            pais=item.get("pais"),
        )
        resultado = upsert_partida(
            db,
            edicao_id=edicao.id,
            data_partida=date.fromisoformat(item["data"]),
            hora_partida=_parse_hora(item.get("hora")),
            estadio_id=estadio.id if estadio else None,
            mandante_id=mandante.id,
            visitante_id=visitante.id,
            gols_mandante=item.get("gols_mandante"),
            gols_visitante=item.get("gols_visitante"),
            penaltis_mandante=item.get("penaltis_mandante"),
            penaltis_visitante=item.get("penaltis_visitante"),
            status=item.get("status", "finalizada"),
            publico=item.get("publico"),
            fonte_origem=fonte_origem,
            fonte_id_externo=item.get("id_externo"),
        )
        resumo.somar(resultado)

    for titulo in dados.get("conquistas", []):
        clube = resolver_ou_criar_clube(db, titulo["clube"])
        edicao = resolver_ou_criar_edicao(
            db,
            nome_competicao=titulo["competicao"]["nome"],
            temporada=str(titulo["ano"]),
            categoria=titulo["competicao"].get("categoria", "liga"),
            ambito=titulo["competicao"].get("ambito", "nacional"),
            oficial=bool(titulo["competicao"].get("oficial", True)),
        )
        resultado = upsert_conquista(
            db,
            clube_id=clube.id,
            competicao_id=edicao.competicao_id,
            edicao_id=edicao.id,
            ano=int(titulo["ano"]),
            titulo_exibicao=titulo["titulo_exibicao"],
            invicto=bool(titulo.get("invicto", False)),
            tecnico_nome=titulo.get("tecnico"),
        )
        resumo.somar(resultado)

    for marco in dados.get("marcos_historicos", []):
        clube = resolver_ou_criar_clube(db, marco["clube"])
        data_exata = date.fromisoformat(marco["data_exata"]) if marco.get("data_exata") else None
        resultado = upsert_marco_historico(
            db,
            clube_id=clube.id,
            ano=int(marco["ano"]),
            data_exata=data_exata,
            titulo=marco["titulo"],
            narrativa_markdown=marco["narrativa"],
            ordem=int(marco.get("ordem", 0)),
        )
        resumo.somar(resultado)

    for rec in dados.get("recordes", []):
        clube = resolver_ou_criar_clube(db, rec["clube"])
        resultado = upsert_recorde(
            db,
            clube_id=clube.id,
            categoria=rec["categoria"],
            titulo=rec["titulo"],
            valor_destaque=rec["valor_destaque"],
            descricao=rec.get("descricao"),
        )
        resumo.somar(resultado)

    for part in dados.get("participacoes", []):
        partida = db.scalar(
            select(Partida).where(Partida.data_partida == date.fromisoformat(part["data"]))
        )
        if not partida:
            continue
        clube = resolver_ou_criar_clube(db, part["clube"])
        jogador = resolver_ou_criar_jogador(
            db,
            nome=part["jogador"],
            posicao=part.get("posicao"),
            nacionalidade=part.get("nacionalidade", "Brasil"),
        )
        resultado = upsert_participacao_partida(
            db,
            partida_id=partida.id,
            jogador_id=jogador.id,
            clube_id=clube.id,
            gols=int(part.get("gols", 0)),
            assistencias=int(part.get("assistencias", 0)),
            titular=bool(part.get("titular", True)),
        )
        resumo.somar(resultado)

    for pessoa in dados.get("pessoas", []):
        clube = resolver_ou_criar_clube(db, pessoa["clube"])
        resultado = upsert_pessoa_clube(
            db,
            clube_id=clube.id,
            nome=pessoa["nome"],
            papel=pessoa["papel"],
            periodo_texto=pessoa.get("periodo_texto"),
            titulos_total=int(pessoa.get("titulos_total", 0)),
            jogos=int(pessoa.get("jogos", 0)),
            vitorias=int(pessoa.get("vitorias", 0)),
            empates=int(pessoa.get("empates", 0)),
            derrotas=int(pessoa.get("derrotas", 0)),
            gols_pro=int(pessoa.get("gols_pro", 0)),
            gols_contra=int(pessoa.get("gols_contra", 0)),
            observacoes=pessoa.get("observacoes"),
        )
        resumo.somar(resultado)

    registrar_log_ingestao(
        db,
        fonte=fonte_origem,
        status="sucesso",
        resumo=resumo,
        detalhes=f"Arquivo: {caminho.name}",
    )
    db.commit()
    return resumo
