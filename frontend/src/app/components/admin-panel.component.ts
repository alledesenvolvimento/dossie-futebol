import { Component, OnInit, computed, inject, input, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { PartidaItem } from '../models/dossie.models';
import { AdminService, ClubeAdmin, LogIngestao } from '../services/admin.service';

type AbaAdmin = 'clubes' | 'historia' | 'midia' | 'ingestao';

@Component({
  selector: 'app-admin-panel',
  standalone: true,
  imports: [FormsModule],
  template: `
    <section class="admin-shell">
      <div class="admin-head">
        <div>
          <span class="tag">Área Protegida</span>
          <h2>Curadoria & Ingestão</h2>
        </div>
        <div class="admin-actions">
          @if (adminService.autenticado()) {
            <button type="button" class="btn" (click)="sair()">Sair</button>
          }
          <button type="button" class="btn active" (click)="fechar.emit()">Voltar ao Portal</button>
        </div>
      </div>

      @if (!adminService.autenticado()) {
        <form class="login-box" (ngSubmit)="entrar()">
          <label>
            <span>Senha administrativa (.env):</span>
            <input
              type="password"
              class="input-ctrl"
              [(ngModel)]="senha"
              name="senha"
              placeholder="Digite a ADMIN_PASSWORD"
              required
            />
          </label>
          <button type="submit" class="btn active">Entrar</button>
          @if (erroLogin()) {
            <span class="err-msg">{{ erroLogin() }}</span>
          }
        </form>
      } @else {
        @if (mensagem()) {
          <div class="ok-banner">{{ mensagem() }}</div>
        }

        <nav class="admin-tabs">
          <button
            type="button"
            class="btn"
            [class.active]="abaAdmin() === 'clubes'"
            (click)="abaAdmin.set('clubes')"
          >
            Escudos & Clubes ({{ clubesFiltrados().length }})
          </button>
          <button
            type="button"
            class="btn"
            [class.active]="abaAdmin() === 'historia'"
            (click)="abaAdmin.set('historia')"
          >
            História & Recordes
          </button>
          <button
            type="button"
            class="btn"
            [class.active]="abaAdmin() === 'midia'"
            (click)="abaAdmin.set('midia')"
          >
            Mídia da Partida
          </button>
          <button
            type="button"
            class="btn"
            [class.active]="abaAdmin() === 'ingestao'"
            (click)="abaAdmin.set('ingestao')"
          >
            Ingestão & Logs
          </button>
        </nav>

        @if (abaAdmin() === 'clubes') {
          <div class="admin-card">
            <div class="card-toolbar">
              <h3>Escudos dos Clubes</h3>
              <div class="toolbar-controls">
                <input
                  type="search"
                  class="input-ctrl search-box"
                  [ngModel]="buscaClube()"
                  (ngModelChange)="buscaClube.set($event); paginaClubes.set(1)"
                  name="buscaClube"
                  placeholder="Buscar clube pelo nome..."
                />
                <label class="chk-inline">
                  <input
                    type="checkbox"
                    [ngModel]="somenteSemEscudo()"
                    (ngModelChange)="somenteSemEscudo.set($event); paginaClubes.set(1)"
                    name="somenteSemEscudo"
                  />
                  <span>Somente sem escudo</span>
                </label>
              </div>
            </div>

            @for (c of clubesPaginados(); track c.id) {
              <div class="clube-row">
                <div class="clube-id">
                  @if (c.escudo_url) {
                    <img class="mini-escudo" [src]="c.escudo_url" [alt]="c.nome_curto" />
                  } @else {
                    <span class="mini-fallback">—</span>
                  }
                  <span class="clube-name">{{ c.nome_curto }}</span>
                </div>
                <input
                  type="url"
                  class="input-ctrl"
                  [(ngModel)]="c.escudo_url"
                  [name]="'escudo_' + c.id"
                  placeholder="URL do escudo (SVG/PNG)"
                />
                <button type="button" class="btn" (click)="salvarEscudo(c)">Salvar</button>
              </div>
            } @empty {
              <p class="muted">Nenhum clube encontrado para esse filtro.</p>
            }

            @if (totalPaginasClubes() > 1) {
              <div class="pager">
                <button
                  type="button"
                  class="btn"
                  [disabled]="paginaClubes() <= 1"
                  (click)="paginaClubes.set(paginaClubes() - 1)"
                >
                  Anterior
                </button>
                <span class="muted">
                  Página {{ paginaClubes() }} de {{ totalPaginasClubes() }}
                </span>
                <button
                  type="button"
                  class="btn"
                  [disabled]="paginaClubes() >= totalPaginasClubes()"
                  (click)="paginaClubes.set(paginaClubes() + 1)"
                >
                  Próxima
                </button>
              </div>
            }
          </div>
        }

        @if (abaAdmin() === 'historia') {
          <div class="admin-grid">
            <div class="admin-card">
              <h3>Novo Marco Histórico</h3>
              <div class="form-stack">
                <input
                  type="number"
                  class="input-ctrl"
                  [(ngModel)]="marcoAno"
                  name="marcoAno"
                  placeholder="Ano (ex: 1942)"
                />
                <input
                  type="text"
                  class="input-ctrl"
                  [(ngModel)]="marcoTitulo"
                  name="marcoTitulo"
                  placeholder="Título do marco"
                />
                <textarea
                  class="input-ctrl"
                  rows="3"
                  [(ngModel)]="marcoNarrativa"
                  name="marcoNarrativa"
                  placeholder="Narrativa histórica..."
                ></textarea>
                <button type="button" class="btn active" (click)="salvarMarco()">
                  Adicionar Marco
                </button>
              </div>
            </div>

            <div class="admin-card">
              <h3>Novo Recorde do Clube</h3>
              <div class="form-stack">
                <input
                  type="text"
                  class="input-ctrl"
                  [(ngModel)]="recCategoria"
                  name="recCategoria"
                  placeholder="Categoria (ex: titulo, goleada)"
                />
                <input
                  type="text"
                  class="input-ctrl"
                  [(ngModel)]="recTitulo"
                  name="recTitulo"
                  placeholder="Título do recorde"
                />
                <input
                  type="text"
                  class="input-ctrl"
                  [(ngModel)]="recValor"
                  name="recValor"
                  placeholder="Valor destaque (ex: 12 títulos)"
                />
                <button type="button" class="btn active" (click)="salvarRecorde()">
                  Adicionar Recorde
                </button>
              </div>
            </div>
          </div>
        }

        @if (abaAdmin() === 'midia') {
          <div class="admin-card">
            <h3>Mídia da Partida em Foco</h3>
            @if (partidaEmFoco(); as p) {
              <p class="muted">
                Partida selecionada: <strong>{{ p.mandante_nome }} x {{ p.visitante_nome }}</strong>
                ({{ p.data_partida }})
              </p>
              <div class="form-stack" style="max-width: 560px;">
                <input
                  type="url"
                  class="input-ctrl"
                  [(ngModel)]="midiaUrl"
                  name="midiaUrl"
                  placeholder="https://www.youtube.com/embed/..."
                />
                <button type="button" class="btn active" (click)="salvarMidia(p.id)">
                  Anexar Vídeo na Partida
                </button>
              </div>
            } @else {
              <p class="muted">
                Volte ao portal, clique em uma partida na tabela e abra a Curadoria para anexar vídeo.
              </p>
            }
          </div>
        }

        @if (abaAdmin() === 'ingestao') {
          <div class="admin-card">
            <div class="card-toolbar">
              <h3>Ingestão & Histórico de Execuções</h3>
              <div class="toolbar-controls">
                <label class="chk-inline">
                  <span>Ano:</span>
                  <input
                    type="number"
                    class="input-ctrl"
                    style="width: 96px;"
                    [(ngModel)]="anoSync"
                    name="anoSync"
                    min="1915"
                    max="2100"
                  />
                </label>
                <button
                  type="button"
                  class="btn active"
                  [disabled]="sincronizando()"
                  (click)="rodarVerdazzo()"
                >
                  {{ sincronizando() ? 'Atualizando...' : 'Atualizar Resultados (Verdazzo)' }}
                </button>
                <button
                  type="button"
                  class="btn"
                  [disabled]="sincronizando()"
                  (click)="rodarVideos()"
                >
                  Buscar Vídeos
                </button>
                <button
                  type="button"
                  class="btn"
                  [disabled]="sincronizando()"
                  (click)="rodarWikimedia()"
                >
                  Buscar Escudos (Wikimedia)
                </button>
              </div>
            </div>
            @if (logs().length > 0) {
              <table class="log-table">
                <thead>
                  <tr>
                    <th>Fonte</th>
                    <th>Status</th>
                    <th>Inseridos</th>
                    <th>Atualizados</th>
                    <th>Ignorados (Curados)</th>
                    <th>Detalhes</th>
                  </tr>
                </thead>
                <tbody>
                  @for (l of logs(); track l.id) {
                    <tr>
                      <td><strong>{{ l.fonte }}</strong></td>
                      <td>{{ l.status }}</td>
                      <td>{{ l.inseridos }}</td>
                      <td>{{ l.atualizados }}</td>
                      <td>{{ l.ignorados_curados }}</td>
                      <td class="muted">{{ l.detalhes || '—' }}</td>
                    </tr>
                  }
                </tbody>
              </table>
            } @else {
              <p class="muted">Nenhum log de ingestão registrado ainda.</p>
            }
          </div>
        }
      }
    </section>
  `,
  styles: `
    .admin-shell {
      margin-top: 1.25rem;
      padding: 1.5rem;
      border-radius: 14px;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
    }
    .admin-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 1rem;
      margin-bottom: 1rem;
    }
    .admin-head h2 {
      margin: 0.25rem 0 0;
    }
    .admin-actions,
    .admin-tabs {
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
    }
    .admin-tabs {
      margin-bottom: 1rem;
    }
    .login-box {
      display: flex;
      flex-wrap: wrap;
      align-items: flex-end;
      gap: 0.75rem;
    }
    .admin-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 1rem;
    }
    .admin-card {
      background: var(--bg-surface-alt);
      border: 1px solid var(--border-subtle);
      border-radius: 12px;
      padding: 1.15rem;
    }
    .admin-card h3 {
      margin: 0 0 0.75rem;
      font-size: 1.05rem;
    }
    .card-toolbar {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 0.75rem;
      margin-bottom: 1rem;
    }
    .card-toolbar h3 {
      margin: 0;
    }
    .toolbar-controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.75rem;
    }
    .search-box {
      min-width: 240px;
    }
    .chk-inline {
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      font-size: 0.88rem;
    }
    .clube-row {
      display: grid;
      grid-template-columns: 200px 1fr auto;
      gap: 0.6rem;
      align-items: center;
      margin-bottom: 0.55rem;
    }
    .clube-id {
      display: flex;
      align-items: center;
      gap: 0.5rem;
    }
    .mini-escudo {
      width: 24px;
      height: 24px;
      object-fit: contain;
      flex-shrink: 0;
    }
    .mini-fallback {
      width: 24px;
      text-align: center;
      color: var(--text-muted);
    }
    .clube-name {
      font-size: 0.88rem;
      font-weight: 600;
    }
    .pager {
      display: flex;
      align-items: center;
      gap: 0.75rem;
      margin-top: 1rem;
    }
    .form-stack {
      display: grid;
      gap: 0.55rem;
    }
    .input-ctrl {
      padding: 0.48rem 0.7rem;
      border-radius: 8px;
      border: 1px solid var(--border-subtle);
      background: var(--bg-surface);
      color: var(--text-primary);
      width: 100%;
    }
    .btn {
      padding: 0.48rem 0.9rem;
      border-radius: 8px;
      border: 1px solid var(--border-subtle);
      background: var(--bg-surface);
      color: var(--text-primary);
      cursor: pointer;
      font-weight: 500;
    }
    .btn:disabled {
      opacity: 0.45;
      cursor: not-allowed;
    }
    .btn.active {
      background: var(--accent);
      color: var(--accent-contrast);
      border-color: var(--accent);
    }
    .tag {
      display: inline-block;
      padding: 0.15rem 0.55rem;
      border-radius: 999px;
      font-size: 0.75rem;
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 600;
    }
    .ok-banner {
      margin-bottom: 0.85rem;
      padding: 0.6rem 0.85rem;
      border-radius: 8px;
      background: var(--accent-soft);
      color: var(--accent);
      font-weight: 600;
    }
    .err-msg {
      color: #c0564b;
      font-weight: 600;
    }
    .muted {
      color: var(--text-muted);
      font-size: 0.88rem;
    }
    .log-table {
      width: 100%;
      border-collapse: collapse;
    }
    .log-table th,
    .log-table td {
      text-align: left;
      padding: 0.6rem 0.5rem;
      border-bottom: 1px solid var(--border-subtle);
      font-size: 0.88rem;
    }
  `,
})
export class AdminPanelComponent implements OnInit {
  protected readonly adminService = inject(AdminService);

  readonly clubeSlug = input.required<string>();
  readonly partidaEmFoco = input<PartidaItem | null>(null);
  readonly fechar = output<void>();
  readonly atualizado = output<void>();

  protected readonly abaAdmin = signal<AbaAdmin>('clubes');
  protected readonly buscaClube = signal('');
  protected readonly somenteSemEscudo = signal(false);
  protected readonly paginaClubes = signal(1);
  private readonly tamanhoPagina = 15;

  protected senha = '';
  protected readonly erroLogin = signal('');
  protected readonly mensagem = signal('');
  protected readonly clubes = signal<ClubeAdmin[]>([]);
  protected readonly logs = signal<LogIngestao[]>([]);

  protected readonly clubesFiltrados = computed(() => {
    const termo = this.buscaClube().trim().toLowerCase();
    const semEscudo = this.somenteSemEscudo();
    return this.clubes().filter((c) => {
      if (semEscudo && c.escudo_url) {
        return false;
      }
      if (termo && !c.nome_curto.toLowerCase().includes(termo) && !c.nome.toLowerCase().includes(termo)) {
        return false;
      }
      return true;
    });
  });

  protected readonly totalPaginasClubes = computed(() =>
    Math.max(1, Math.ceil(this.clubesFiltrados().length / this.tamanhoPagina))
  );

  protected readonly clubesPaginados = computed(() => {
    const inicio = (this.paginaClubes() - 1) * this.tamanhoPagina;
    return this.clubesFiltrados().slice(inicio, inicio + this.tamanhoPagina);
  });

  protected marcoAno: number | null = null;
  protected marcoTitulo = '';
  protected marcoNarrativa = '';

  protected recCategoria = 'titulo';
  protected recTitulo = '';
  protected recValor = '';

  protected midiaUrl = '';
  protected anoSync = new Date().getFullYear();
  protected readonly sincronizando = signal(false);

  ngOnInit(): void {
    if (this.adminService.autenticado()) {
      this.carregarDadosAdmin();
    }
  }

  protected entrar(): void {
    this.erroLogin.set('');
    this.adminService.login(this.senha).subscribe({
      next: () => {
        this.senha = '';
        this.carregarDadosAdmin();
      },
      error: () => this.erroLogin.set('Senha inválida.'),
    });
  }

  protected sair(): void {
    this.adminService.logout().subscribe();
  }

  protected carregarDadosAdmin(): void {
    this.adminService.listarClubes().subscribe({
      next: (lista) => this.clubes.set(lista),
      error: () => this.adminService.autenticado.set(false),
    });
    this.adminService.listarLogs().subscribe({
      next: (lista) => this.logs.set(lista),
    });
  }

  protected salvarEscudo(clube: ClubeAdmin): void {
    this.adminService.atualizarEscudoClube(clube.id, clube.escudo_url || '').subscribe({
      next: () => {
        this.mensagem.set(`Escudo de ${clube.nome_curto} salvo (curado manualmente).`);
        this.atualizado.emit();
      },
    });
  }

  protected salvarMarco(): void {
    if (!this.marcoAno || !this.marcoTitulo.trim() || !this.marcoNarrativa.trim()) {
      return;
    }
    this.adminService
      .criarMarco(this.clubeSlug(), {
        ano: this.marcoAno,
        titulo: this.marcoTitulo.trim(),
        narrativa_markdown: this.marcoNarrativa.trim(),
      })
      .subscribe({
        next: () => {
          this.marcoAno = null;
          this.marcoTitulo = '';
          this.marcoNarrativa = '';
          this.mensagem.set('Marco histórico adicionado!');
          this.atualizado.emit();
        },
      });
  }

  protected salvarRecorde(): void {
    if (!this.recTitulo.trim() || !this.recValor.trim()) {
      return;
    }
    this.adminService
      .criarRecorde(this.clubeSlug(), {
        categoria: this.recCategoria.trim() || 'geral',
        titulo: this.recTitulo.trim(),
        valor_destaque: this.recValor.trim(),
      })
      .subscribe({
        next: () => {
          this.recTitulo = '';
          this.recValor = '';
          this.mensagem.set('Recorde adicionado!');
          this.atualizado.emit();
        },
      });
  }

  protected salvarMidia(partidaId: number): void {
    if (!this.midiaUrl.trim()) {
      return;
    }
    this.adminService
      .adicionarMidiaPartida(partidaId, {
        tipo: 'melhores_momentos',
        provedor: 'youtube',
        url_ou_embed: this.midiaUrl.trim(),
      })
      .subscribe({
        next: () => {
          this.midiaUrl = '';
          this.mensagem.set('Vídeo anexado à partida!');
          this.atualizado.emit();
        },
      });
  }

  protected rodarVideos(): void {
    this.sincronizando.set(true);
    this.adminService.executarVideos().subscribe({
      next: (res) => {
        this.mensagem.set(`Busca de vídeos concluída: ${res.inseridos} novos vídeos vinculados.`);
        this.sincronizando.set(false);
        this.carregarDadosAdmin();
        this.atualizado.emit();
      },
      error: () => this.sincronizando.set(false),
    });
  }

  protected rodarWikimedia(): void {
    this.sincronizando.set(true);
    this.adminService.executarWikimedia().subscribe({
      next: (res) => {
        this.mensagem.set(`Wikimedia concluído: ${res.atualizados} escudos atualizados.`);
        this.sincronizando.set(false);
        this.carregarDadosAdmin();
        this.atualizado.emit();
      },
      error: () => this.sincronizando.set(false),
    });
  }

  protected rodarVerdazzo(): void {
    this.sincronizando.set(true);
    this.adminService.executarVerdazzo(this.anoSync, this.anoSync).subscribe({
      next: (res) => {
        this.mensagem.set(
          `Resultados (${this.anoSync}) atualizados: ${res.inseridos} novos, ${res.atualizados} atualizados.`
        );
        this.sincronizando.set(false);
        this.carregarDadosAdmin();
        this.atualizado.emit();
      },
      error: () => this.sincronizando.set(false),
    });
  }
}
