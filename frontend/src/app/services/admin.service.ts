import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';

export interface ClubeAdmin {
  id: number;
  slug: string;
  nome: string;
  nome_curto: string;
  sigla: string | null;
  escudo_url: string | null;
  resumo_historia: string | null;
  ativo_no_portal: boolean;
  curado_manual: boolean;
}

export interface LogIngestao {
  id: number;
  fonte: string;
  executado_em: string;
  status: string;
  inseridos: number;
  atualizados: number;
  ignorados_curados: number;
  detalhes: string | null;
}

@Injectable({ providedIn: 'root' })
export class AdminService {
  private readonly http = inject(HttpClient);
  private readonly storageKey = 'dossie_admin_token';

  readonly autenticado = signal<boolean>(Boolean(this.obterToken()));

  private obterToken(): string | null {
    try {
      return sessionStorage.getItem(this.storageKey);
    } catch {
      return null;
    }
  }

  private headers(): HttpHeaders {
    const token = this.obterToken();
    return token ? new HttpHeaders({ Authorization: `Bearer ${token}` }) : new HttpHeaders();
  }

  login(senha: string): Observable<{ access_token: string }> {
    return this.http.post<{ access_token: string }>('/api/admin/login', { senha }).pipe(
      tap((res) => {
        try {
          sessionStorage.setItem(this.storageKey, res.access_token);
        } catch {
          // ignore storage errors in restricted environments
        }
        this.autenticado.set(true);
      })
    );
  }

  logout(): Observable<unknown> {
    return this.http.post('/api/admin/logout', {}).pipe(
      tap(() => {
        try {
          sessionStorage.removeItem(this.storageKey);
        } catch {
          // ignore
        }
        this.autenticado.set(false);
      })
    );
  }

  listarClubes(): Observable<ClubeAdmin[]> {
    return this.http.get<ClubeAdmin[]>('/api/admin/clubes', { headers: this.headers() });
  }

  atualizarEscudoClube(clubeId: number, escudoUrl: string): Observable<ClubeAdmin> {
    return this.http.patch<ClubeAdmin>(
      `/api/admin/clubes/${clubeId}`,
      { escudo_url: escudoUrl || null },
      { headers: this.headers() }
    );
  }

  criarMarco(
    slug: string,
    payload: { ano: number; titulo: string; narrativa_markdown: string }
  ): Observable<unknown> {
    return this.http.post(`/api/admin/clubes/${slug}/marcos`, payload, {
      headers: this.headers(),
    });
  }

  criarRecorde(
    slug: string,
    payload: { categoria: string; titulo: string; valor_destaque: string; descricao?: string }
  ): Observable<unknown> {
    return this.http.post(`/api/admin/clubes/${slug}/recordes`, payload, {
      headers: this.headers(),
    });
  }

  adicionarMidiaPartida(
    partidaId: number,
    payload: { tipo: string; provedor: string; url_ou_embed: string; titulo?: string }
  ): Observable<unknown> {
    return this.http.post(`/api/admin/partidas/${partidaId}/midias`, payload, {
      headers: this.headers(),
    });
  }

  executarWikimedia(): Observable<{ atualizados: number }> {
    return this.http.post<{ atualizados: number }>(
      '/api/admin/ingestao/wikimedia',
      {},
      { headers: this.headers() }
    );
  }

  executarVerdazzo(
    anoInicio: number,
    anoFim: number
  ): Observable<{ inseridos: number; atualizados: number; ignorados_curados: number }> {
    return this.http.post<{
      inseridos: number;
      atualizados: number;
      ignorados_curados: number;
    }>(
      '/api/admin/ingestao/verdazzo',
      { ano_inicio: anoInicio, ano_fim: anoFim },
      { headers: this.headers() }
    );
  }

  executarVideos(): Observable<{ inseridos: number }> {
    return this.http.post<{ inseridos: number }>(
      '/api/admin/ingestao/videos',
      {},
      { headers: this.headers() }
    );
  }

  listarLogs(): Observable<LogIngestao[]> {
    return this.http.get<LogIngestao[]>('/api/admin/ingestao/logs', {
      headers: this.headers(),
    });
  }
}
