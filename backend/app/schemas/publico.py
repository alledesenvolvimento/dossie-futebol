from datetime import date, time

from pydantic import BaseModel, ConfigDict


class EstatisticasClubeOut(BaseModel):
    jogos: int
    vitorias: int
    empates: int
    derrotas: int
    gols_pro: int
    gols_contra: int
    saldo_gols: int
    aproveitamento_pct: float
    titulos_total: int = 0


class ClubeResumoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    nome: str
    nome_curto: str
    sigla: str | None
    pais: str
    cidade: str | None
    fundacao_data: date | None
    escudo_url: str | None
    resumo_historia: str | None
    estatisticas: EstatisticasClubeOut


class MidiaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tipo: str
    provedor: str
    url_ou_embed: str
    titulo: str | None


class EscalacaoItemOut(BaseModel):
    jogador_id: int
    jogador_slug: str
    jogador_nome: str
    foto_url: str | None = None
    titular: bool
    gols: int
    assistencias: int
    cartoes_amarelos: int
    cartao_vermelho: bool


class PartidaItemOut(BaseModel):
    id: int
    data_partida: date
    hora_partida: time | None
    competicao_nome: str
    competicao_oficial: bool
    categoria: str
    temporada: str
    estadio_nome: str | None
    mandante_id: int
    mandante_nome: str
    mandante_slug: str
    mandante_escudo_url: str | None = None
    visitante_id: int
    visitante_nome: str
    visitante_slug: str
    visitante_escudo_url: str | None = None
    gols_mandante: int | None
    gols_visitante: int | None
    penaltis_mandante: int | None
    penaltis_visitante: int | None
    status: str
    publico: int | None
    observacoes_curadas: str | None
    midias: list[MidiaOut] = []
    escalacao: list[EscalacaoItemOut] = []


class PartidaListaOut(BaseModel):
    items: list[PartidaItemOut]
    total: int
    pagina: int
    tamanho_pagina: int


class AdversarioResumoOut(BaseModel):
    adversario_id: int
    adversario_nome: str
    adversario_slug: str
    adversario_escudo_url: str | None = None
    jogos: int
    vitorias: int
    empates: int
    derrotas: int
    gols_pro: int
    gols_contra: int
    saldo_gols: int
    aproveitamento_pct: float


class ConquistaOut(BaseModel):
    id: int
    ano: int
    titulo_exibicao: str
    competicao_nome: str
    categoria: str
    oficial: bool
    invicto: bool
    artilheiro_texto: str | None
    tecnico_nome: str | None
    resumo_curado: str | None


class RecordeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    categoria: str
    titulo: str
    valor_destaque: str
    descricao: str | None
    partida_relacionada_id: int | None
    jogador_relacionado_id: int | None


class MarcoHistoricoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ano: int
    data_exata: date | None
    titulo: str
    narrativa_markdown: str
    imagem_url: str | None
    ordem: int


class JogadorResumoOut(BaseModel):
    id: int
    slug: str
    nome: str
    posicao: str | None
    nacionalidade: str | None
    idade: int | None = None
    altura_cm: int | None = None
    peso_kg: int | None = None
    foto_url: str | None
    jogos: int
    vitorias: int = 0
    empates: int = 0
    derrotas: int = 0
    gols: int
    assistencias: int = 0
    titulos: int = 0
    aproveitamento_pct: float = 0.0


class JogadorParticipacaoRecenteOut(BaseModel):
    partida_id: int
    data_partida: date
    temporada: str
    competicao_nome: str
    mandante_nome: str
    visitante_nome: str
    gols_mandante: int | None
    gols_visitante: int | None
    gols: int
    assistencias: int
    cartoes_amarelos: int
    cartao_vermelho: bool


class JogadorFichaOut(BaseModel):
    id: int
    slug: str
    nome: str
    nome_completo: str | None
    data_nascimento: date | None
    nacionalidade: str | None
    posicao: str | None
    idade: int | None = None
    altura_cm: int | None = None
    peso_kg: int | None = None
    foto_url: str | None
    biografia_curada: str | None
    jogos: int
    vitorias: int
    empates: int
    derrotas: int
    gols: int
    assistencias: int
    titulos: int
    aproveitamento_pct: float
    temporadas: list[str]
    ultimas_partidas: list[JogadorParticipacaoRecenteOut]


class DashboardAnoOut(BaseModel):
    temporada: str
    jogos: int
    vitorias: int
    empates: int
    derrotas: int
    gols_pro: int
    gols_contra: int
    aproveitamento_pct: float


class DashboardMandoOut(BaseModel):
    mando: str
    jogos: int
    vitorias: int
    empates: int
    derrotas: int
    aproveitamento_pct: float


class DashboardCategoriaOut(BaseModel):
    categoria: str
    oficial: bool
    jogos: int
    vitorias: int
    gols_pro: int


class DashboardClubeOut(BaseModel):
    temporadas_disponiveis: list[str]
    por_ano: list[DashboardAnoOut]
    por_mando: list[DashboardMandoOut]
    por_categoria: list[DashboardCategoriaOut]


class TorneioResumoOut(BaseModel):
    competicao_id: int
    competicao_nome: str
    categoria: str
    ambito: str
    oficial: bool
    jogos: int
    vitorias: int
    empates: int
    derrotas: int
    gols_pro: int
    gols_contra: int
    saldo_gols: int
    aproveitamento_pct: float
    titulos: int


class PessoaClubeOut(BaseModel):
    id: int
    slug: str
    nome: str
    papel: str
    periodo_texto: str | None
    titulos_total: int
    jogos: int
    vitorias: int
    empates: int
    derrotas: int
    gols_pro: int
    gols_contra: int
    saldo_gols: int
    aproveitamento_pct: float
    observacoes: str | None
