import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import {
  AdversarioResumo,
  ClubeResumo,
  ConquistaItem,
  DashboardClube,
  JogadorFicha,
  JogadorResumo,
  MarcoHistoricoItem,
  PartidaItem,
  PartidaLista,
  PessoaClube,
  RecordeItem,
  TorneioResumo,
} from '../models/dossie.models';

export type FiltroOficial = 'todos' | 'oficiais' | 'amistosos';

@Injectable({ providedIn: 'root' })
export class DossieService {
  private readonly http = inject(HttpClient);

  private montarParams(oficial: FiltroOficial, temporada: string): HttpParams {
    let params = new HttpParams();
    if (oficial === 'oficiais') {
      params = params.set('oficial', 'true');
    } else if (oficial === 'amistosos') {
      params = params.set('oficial', 'false');
    }
    if (temporada) {
      params = params.set('temporada', temporada);
    }
    return params;
  }

  obterClube(slug: string, oficial: FiltroOficial, temporada: string): Observable<ClubeResumo> {
    return this.http.get<ClubeResumo>(`/api/clubes/${slug}`, {
      params: this.montarParams(oficial, temporada),
    });
  }

  obterDashboard(
    slug: string,
    oficial: FiltroOficial,
    temporada: string
  ): Observable<DashboardClube> {
    return this.http.get<DashboardClube>(`/api/clubes/${slug}/dashboard`, {
      params: this.montarParams(oficial, temporada),
    });
  }

  listarPartidas(
    slug: string,
    oficial: FiltroOficial,
    temporada: string,
    mando: '' | 'casa' | 'fora',
    busca: string,
    incluirSemPlacar = false,
    pagina = 1,
    competicaoId = ''
  ): Observable<PartidaLista> {
    let params = this.montarParams(oficial, temporada)
      .set('tamanho_pagina', '50')
      .set('pagina', String(pagina))
      .set('apenas_finalizadas', incluirSemPlacar ? 'false' : 'true');
    if (competicaoId) {
      params = params.set('competicao_id', competicaoId);
    }
    if (mando) {
      params = params.set('mando', mando);
    }
    if (busca.trim()) {
      params = params.set('busca', busca.trim());
    }
    return this.http.get<PartidaLista>(`/api/clubes/${slug}/partidas`, { params });
  }

  listarAdversarios(slug: string, oficial: FiltroOficial): Observable<AdversarioResumo[]> {
    return this.http.get<AdversarioResumo[]>(`/api/clubes/${slug}/adversarios`, {
      params: this.montarParams(oficial, ''),
    });
  }

  listarConquistas(slug: string, oficial: FiltroOficial): Observable<ConquistaItem[]> {
    return this.http.get<ConquistaItem[]>(`/api/clubes/${slug}/conquistas`, {
      params: this.montarParams(oficial, ''),
    });
  }

  listarRecordes(slug: string): Observable<RecordeItem[]> {
    return this.http.get<RecordeItem[]>(`/api/clubes/${slug}/recordes`);
  }

  listarHistoria(slug: string): Observable<MarcoHistoricoItem[]> {
    return this.http.get<MarcoHistoricoItem[]>(`/api/clubes/${slug}/historia`);
  }

  listarJogadores(slug: string, temporada = '', busca = ''): Observable<JogadorResumo[]> {
    let params = new HttpParams();
    if (temporada) {
      params = params.set('temporada', temporada);
    }
    if (busca.trim()) {
      params = params.set('busca', busca.trim());
    }
    return this.http.get<JogadorResumo[]>(`/api/clubes/${slug}/jogadores`, { params });
  }

  obterFichaJogador(jogadorSlug: string): Observable<JogadorFicha> {
    return this.http.get<JogadorFicha>(`/api/jogadores/${jogadorSlug}`);
  }

  obterDetalhePartida(partidaId: number): Observable<PartidaItem> {
    return this.http.get<PartidaItem>(`/api/partidas/${partidaId}`);
  }

  listarTorneios(
    slug: string,
    oficial: FiltroOficial,
    temporada: string
  ): Observable<TorneioResumo[]> {
    return this.http.get<TorneioResumo[]>(`/api/clubes/${slug}/torneios`, {
      params: this.montarParams(oficial, temporada),
    });
  }

  listarComissao(slug: string): Observable<PessoaClube[]> {
    return this.http.get<PessoaClube[]>(`/api/clubes/${slug}/comissao`);
  }
}
