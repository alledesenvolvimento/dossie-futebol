from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class LoginAdminIn(BaseModel):
    senha: str = Field(min_length=1, max_length=200)


class LoginAdminOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ClubeAdminOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    nome: str
    nome_curto: str
    sigla: str | None
    escudo_url: str | None
    resumo_historia: str | None
    ativo_no_portal: bool
    curado_manual: bool


class ClubeAdminUpdateIn(BaseModel):
    nome: str | None = Field(default=None, max_length=160)
    nome_curto: str | None = Field(default=None, max_length=80)
    sigla: str | None = Field(default=None, max_length=16)
    escudo_url: str | None = Field(default=None, max_length=500)
    resumo_historia: str | None = None
    ativo_no_portal: bool | None = None


class MarcoHistoricoCreateIn(BaseModel):
    ano: int = Field(ge=1850, le=2100)
    data_exata: date | None = None
    titulo: str = Field(min_length=2, max_length=200)
    narrativa_markdown: str = Field(min_length=2)
    imagem_url: str | None = Field(default=None, max_length=500)
    ordem: int = 0


class RecordeCreateIn(BaseModel):
    categoria: str = Field(min_length=2, max_length=60)
    titulo: str = Field(min_length=2, max_length=200)
    valor_destaque: str = Field(min_length=1, max_length=120)
    descricao: str | None = None
    partida_relacionada_id: int | None = None
    jogador_relacionado_id: int | None = None


class MidiaCreateIn(BaseModel):
    tipo: str = Field(default="melhores_momentos", max_length=40)
    provedor: str = Field(default="youtube", max_length=40)
    url_ou_embed: str = Field(min_length=5, max_length=700)
    titulo: str | None = Field(default=None, max_length=200)


class PartidaCuradoriaIn(BaseModel):
    gols_mandante: int | None = Field(default=None, ge=0, le=50)
    gols_visitante: int | None = Field(default=None, ge=0, le=50)
    penaltis_mandante: int | None = Field(default=None, ge=0, le=50)
    penaltis_visitante: int | None = Field(default=None, ge=0, le=50)
    publico: int | None = Field(default=None, ge=0)
    observacoes_curadas: str | None = None


class SincronizarVerdazzoIn(BaseModel):
    ano_inicio: int = Field(default=2026, ge=1915, le=2100)
    ano_fim: int = Field(default=2026, ge=1915, le=2100)


class LogIngestaoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    fonte: str
    executado_em: datetime
    status: str
    inseridos: int
    atualizados: int
    ignorados_curados: int
    detalhes: str | None
