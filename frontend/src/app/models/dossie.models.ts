export interface EstatisticasClube {
  jogos: number;
  vitorias: number;
  empates: number;
  derrotas: number;
  gols_pro: number;
  gols_contra: number;
  saldo_gols: number;
  aproveitamento_pct: number;
  titulos_total: number;
}

export interface ClubeResumo {
  id: number;
  slug: string;
  nome: string;
  nome_curto: string;
  sigla: string | null;
  pais: string;
  cidade: string | null;
  fundacao_data: string | null;
  escudo_url: string | null;
  resumo_historia: string | null;
  estatisticas: EstatisticasClube;
}

export interface MidiaItem {
  id: number;
  tipo: string;
  provedor: string;
  url_ou_embed: string;
  titulo: string | null;
}

export interface EscalacaoItem {
  jogador_id: number;
  jogador_slug: string;
  jogador_nome: string;
  foto_url?: string | null;
  titular: boolean;
  gols: number;
  assistencias: number;
  cartoes_amarelos: number;
  cartao_vermelho: boolean;
}

export interface PartidaItem {
  id: number;
  data_partida: string;
  hora_partida: string | null;
  competicao_nome: string;
  competicao_oficial: boolean;
  categoria: string;
  temporada: string;
  estadio_nome: string | null;
  mandante_id: number;
  mandante_nome: string;
  mandante_slug: string;
  mandante_escudo_url?: string | null;
  visitante_id: number;
  visitante_nome: string;
  visitante_slug: string;
  visitante_escudo_url?: string | null;
  gols_mandante: number | null;
  gols_visitante: number | null;
  penaltis_mandante: number | null;
  penaltis_visitante: number | null;
  status: string;
  publico: number | null;
  observacoes_curadas: string | null;
  midias: MidiaItem[];
  escalacao?: EscalacaoItem[];
}

export interface PartidaLista {
  items: PartidaItem[];
  total: number;
  pagina: number;
  tamanho_pagina: number;
}

export interface AdversarioResumo {
  adversario_id: number;
  adversario_nome: string;
  adversario_slug: string;
  adversario_escudo_url?: string | null;
  jogos: number;
  vitorias: number;
  empates: number;
  derrotas: number;
  gols_pro: number;
  gols_contra: number;
  saldo_gols: number;
  aproveitamento_pct: number;
}

export interface ConquistaItem {
  id: number;
  ano: number;
  titulo_exibicao: string;
  competicao_nome: string;
  categoria: string;
  oficial: boolean;
  invicto: boolean;
  artilheiro_texto: string | null;
  tecnico_nome: string | null;
  resumo_curado: string | null;
}

export interface RecordeItem {
  id: number;
  categoria: string;
  titulo: string;
  valor_destaque: string;
  descricao: string | null;
  partida_relacionada_id: number | null;
  jogador_relacionado_id: number | null;
}

export interface MarcoHistoricoItem {
  id: number;
  ano: number;
  data_exata: string | null;
  titulo: string;
  narrativa_markdown: string;
  imagem_url: string | null;
  ordem: number;
}

export interface DashboardAno {
  temporada: string;
  jogos: number;
  vitorias: number;
  empates: number;
  derrotas: number;
  gols_pro: number;
  gols_contra: number;
  aproveitamento_pct: number;
}

export interface DashboardMando {
  mando: string;
  jogos: number;
  vitorias: number;
  empates: number;
  derrotas: number;
  aproveitamento_pct: number;
}

export interface DashboardCategoria {
  categoria: string;
  oficial: boolean;
  jogos: number;
  vitorias: number;
  gols_pro: number;
}

export interface DashboardClube {
  temporadas_disponiveis: string[];
  por_ano: DashboardAno[];
  por_mando: DashboardMando[];
  por_categoria: DashboardCategoria[];
}

export interface JogadorResumo {
  id: number;
  slug: string;
  nome: string;
  posicao: string | null;
  nacionalidade: string | null;
  idade?: number | null;
  altura_cm?: number | null;
  peso_kg?: number | null;
  foto_url: string | null;
  jogos: number;
  vitorias: number;
  empates: number;
  derrotas: number;
  gols: number;
  assistencias: number;
  titulos: number;
  aproveitamento_pct: number;
}

export interface JogadorParticipacaoRecente {
  partida_id: number;
  data_partida: string;
  temporada: string;
  competicao_nome: string;
  mandante_nome: string;
  visitante_nome: string;
  gols_mandante: number | null;
  gols_visitante: number | null;
  gols: number;
  assistencias: number;
  cartoes_amarelos: number;
  cartao_vermelho: boolean;
}

export interface JogadorFicha {
  id: number;
  slug: string;
  nome: string;
  nome_completo: string | null;
  data_nascimento: string | null;
  nacionalidade: string | null;
  posicao: string | null;
  idade?: number | null;
  altura_cm?: number | null;
  peso_kg?: number | null;
  foto_url: string | null;
  biografia_curada: string | null;
  jogos: number;
  vitorias: number;
  empates: number;
  derrotas: number;
  gols: number;
  assistencias: number;
  titulos: number;
  aproveitamento_pct: number;
  temporadas: string[];
  ultimas_partidas: JogadorParticipacaoRecente[];
}

export interface TorneioResumo {
  competicao_id: number;
  competicao_nome: string;
  categoria: string;
  ambito: string;
  oficial: boolean;
  jogos: number;
  vitorias: number;
  empates: number;
  derrotas: number;
  gols_pro: number;
  gols_contra: number;
  saldo_gols: number;
  aproveitamento_pct: number;
  titulos: number;
}

export interface PessoaClube {
  id: number;
  slug: string;
  nome: string;
  papel: string;
  periodo_texto: string | null;
  titulos_total: number;
  jogos: number;
  vitorias: number;
  empates: number;
  derrotas: number;
  gols_pro: number;
  gols_contra: number;
  saldo_gols: number;
  aproveitamento_pct: number;
  observacoes: string | null;
}
