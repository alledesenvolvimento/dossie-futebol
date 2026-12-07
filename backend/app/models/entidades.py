from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Estadio(Base):
    __tablename__ = "estadios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nome: Mapped[str] = mapped_column(String(160), nullable=False)
    cidade: Mapped[str | None] = mapped_column(String(120))
    pais: Mapped[str | None] = mapped_column(String(80))
    capacidade: Mapped[int | None] = mapped_column(Integer)
    foto_url: Mapped[str | None] = mapped_column(String(500))


class Clube(Base):
    __tablename__ = "clubes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    nome: Mapped[str] = mapped_column(String(160), nullable=False)
    nome_curto: Mapped[str] = mapped_column(String(80), nullable=False)
    sigla: Mapped[str | None] = mapped_column(String(16))
    pais: Mapped[str] = mapped_column(String(80), nullable=False, default="Brasil")
    cidade: Mapped[str | None] = mapped_column(String(120))
    fundacao_data: Mapped[date | None] = mapped_column(Date)
    estadio_principal_id: Mapped[int | None] = mapped_column(ForeignKey("estadios.id"))
    escudo_url: Mapped[str | None] = mapped_column(String(500))
    resumo_historia: Mapped[str | None] = mapped_column(Text)
    ativo_no_portal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    curado_manual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    apelidos: Mapped[list["ClubeApelido"]] = relationship(
        back_populates="clube", cascade="all, delete-orphan"
    )


class ClubeApelido(Base):
    __tablename__ = "clube_apelidos"
    __table_args__ = (UniqueConstraint("clube_id", "nome_alternativo", name="uq_clube_apelido"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clube_id: Mapped[int] = mapped_column(ForeignKey("clubes.id", ondelete="CASCADE"))
    nome_alternativo: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    fonte: Mapped[str | None] = mapped_column(String(80))
    codigo_externo: Mapped[str | None] = mapped_column(String(100))

    clube: Mapped["Clube"] = relationship(back_populates="apelidos")


class Competicao(Base):
    __tablename__ = "competicoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    nome: Mapped[str] = mapped_column(String(160), nullable=False)
    categoria: Mapped[str] = mapped_column(String(50), nullable=False)
    ambito: Mapped[str] = mapped_column(String(50), nullable=False)
    oficial: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class EdicaoCompeticao(Base):
    __tablename__ = "edicoes_competicao"
    __table_args__ = (
        UniqueConstraint("competicao_id", "temporada", name="uq_edicao_competicao_temporada"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    competicao_id: Mapped[int] = mapped_column(
        ForeignKey("competicoes.id", ondelete="CASCADE"), nullable=False
    )
    temporada: Mapped[str] = mapped_column(String(20), nullable=False)
    nome_exibicao: Mapped[str] = mapped_column(String(180), nullable=False)
    regulamento_resumo: Mapped[str | None] = mapped_column(Text)


class Partida(Base):
    __tablename__ = "partidas"
    __table_args__ = (
        UniqueConstraint(
            "fonte_origem", "fonte_id_externo", name="uq_partida_fonte_externa"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    edicao_id: Mapped[int] = mapped_column(ForeignKey("edicoes_competicao.id"), nullable=False)
    data_partida: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    hora_partida: Mapped[time | None] = mapped_column(Time)
    estadio_id: Mapped[int | None] = mapped_column(ForeignKey("estadios.id"))
    publico: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="finalizada")

    mandante_id: Mapped[int] = mapped_column(ForeignKey("clubes.id"), nullable=False, index=True)
    visitante_id: Mapped[int] = mapped_column(ForeignKey("clubes.id"), nullable=False, index=True)
    gols_mandante: Mapped[int | None] = mapped_column(Integer)
    gols_visitante: Mapped[int | None] = mapped_column(Integer)
    penaltis_mandante: Mapped[int | None] = mapped_column(Integer)
    penaltis_visitante: Mapped[int | None] = mapped_column(Integer)

    observacoes_curadas: Mapped[str | None] = mapped_column(Text)
    curado_manual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fonte_origem: Mapped[str] = mapped_column(String(80), nullable=False)
    fonte_id_externo: Mapped[str | None] = mapped_column(String(120))
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class Jogador(Base):
    __tablename__ = "jogadores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    nome: Mapped[str] = mapped_column(String(140), nullable=False)
    nome_completo: Mapped[str | None] = mapped_column(String(200))
    data_nascimento: Mapped[date | None] = mapped_column(Date)
    nacionalidade: Mapped[str | None] = mapped_column(String(80))
    posicao: Mapped[str | None] = mapped_column(String(60))
    altura_cm: Mapped[int | None] = mapped_column(Integer)
    peso_kg: Mapped[int | None] = mapped_column(Integer)
    foto_url: Mapped[str | None] = mapped_column(String(500))
    biografia_curada: Mapped[str | None] = mapped_column(Text)
    jogos_historico: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    vitorias_historico: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    empates_historico: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    derrotas_historico: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    gols_historico: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    titulos_historico: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    curado_manual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class ParticipacaoPartida(Base):
    __tablename__ = "participacoes_partida"
    __table_args__ = (
        UniqueConstraint("partida_id", "jogador_id", "clube_id", name="uq_participacao_unica"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    partida_id: Mapped[int] = mapped_column(
        ForeignKey("partidas.id", ondelete="CASCADE"), nullable=False
    )
    jogador_id: Mapped[int] = mapped_column(
        ForeignKey("jogadores.id", ondelete="CASCADE"), nullable=False
    )
    clube_id: Mapped[int] = mapped_column(ForeignKey("clubes.id"), nullable=False)
    titular: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    minutos_jogados: Mapped[int | None] = mapped_column(Integer)
    gols: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    assistencias: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cartoes_amarelos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cartao_vermelho: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Conquista(Base):
    __tablename__ = "conquistas"
    __table_args__ = (
        UniqueConstraint("clube_id", "competicao_id", "ano", name="uq_conquista_clube_comp_ano"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clube_id: Mapped[int] = mapped_column(ForeignKey("clubes.id"), nullable=False, index=True)
    competicao_id: Mapped[int] = mapped_column(ForeignKey("competicoes.id"), nullable=False)
    edicao_id: Mapped[int | None] = mapped_column(ForeignKey("edicoes_competicao.id"))
    ano: Mapped[int] = mapped_column(Integer, nullable=False)
    titulo_exibicao: Mapped[str] = mapped_column(String(200), nullable=False)
    invicto: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    artilheiro_texto: Mapped[str | None] = mapped_column(String(200))
    tecnico_nome: Mapped[str | None] = mapped_column(String(140))
    resumo_curado: Mapped[str | None] = mapped_column(Text)
    curado_manual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Recorde(Base):
    __tablename__ = "recordes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clube_id: Mapped[int] = mapped_column(ForeignKey("clubes.id"), nullable=False, index=True)
    categoria: Mapped[str] = mapped_column(String(60), nullable=False)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    valor_destaque: Mapped[str] = mapped_column(String(120), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text)
    partida_relacionada_id: Mapped[int | None] = mapped_column(ForeignKey("partidas.id"))
    jogador_relacionado_id: Mapped[int | None] = mapped_column(ForeignKey("jogadores.id"))
    curado_manual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class MarcoHistorico(Base):
    __tablename__ = "marcos_historicos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clube_id: Mapped[int] = mapped_column(ForeignKey("clubes.id"), nullable=False, index=True)
    ano: Mapped[int] = mapped_column(Integer, nullable=False)
    data_exata: Mapped[date | None] = mapped_column(Date)
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    narrativa_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    imagem_url: Mapped[str | None] = mapped_column(String(500))
    ordem: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    curado_manual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Midia(Base):
    __tablename__ = "midias"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    entidade_tipo: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    entidade_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    tipo: Mapped[str] = mapped_column(String(40), nullable=False)
    provedor: Mapped[str] = mapped_column(String(40), nullable=False)
    url_ou_embed: Mapped[str] = mapped_column(String(700), nullable=False)
    titulo: Mapped[str | None] = mapped_column(String(200))
    curado_manual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class LogIngestao(Base):
    __tablename__ = "logs_ingestao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fonte: Mapped[str] = mapped_column(String(80), nullable=False)
    executado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    inseridos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    atualizados: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ignorados_curados: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    detalhes: Mapped[str | None] = mapped_column(Text)


class PessoaClube(Base):
    __tablename__ = "pessoas_clube"
    __table_args__ = (
        UniqueConstraint("clube_id", "slug", "papel", name="uq_pessoa_clube_papel"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    clube_id: Mapped[int] = mapped_column(ForeignKey("clubes.id"), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(120), nullable=False)
    nome: Mapped[str] = mapped_column(String(160), nullable=False)
    papel: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    periodo_texto: Mapped[str | None] = mapped_column(String(120))
    titulos_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    jogos: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    vitorias: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    empates: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    derrotas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    gols_pro: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    gols_contra: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    observacoes: Mapped[str | None] = mapped_column(Text)
    curado_manual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
