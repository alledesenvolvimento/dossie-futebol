import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { DomSanitizer, SafeResourceUrl } from '@angular/platform-browser';
import { RouterOutlet } from '@angular/router';
import { forkJoin } from 'rxjs';

import { AdminPanelComponent } from './components/admin-panel.component';

import {
  AdversarioResumo,
  ClubeResumo,
  ConquistaItem,
  DashboardClube,
  JogadorFicha,
  JogadorResumo,
  MarcoHistoricoItem,
  PartidaItem,
  PessoaClube,
  RecordeItem,
  TorneioResumo,
} from './models/dossie.models';
import { DossieService, FiltroOficial } from './services/dossie.service';

export type AbaAtiva =
  | 'partidas'
  | 'torneios'
  | 'conquistas'
  | 'adversarios'
  | 'jogadores'
  | 'comissao'
  | 'recordes'
  | 'historia';

@Component({
  imports: [RouterOutlet, FormsModule, AdminPanelComponent],
  selector: 'app-root',
  styleUrl: './app.css',
  templateUrl: './app.html',
})
export class App implements OnInit {
  private readonly dossieService = inject(DossieService);
  private readonly sanitizer = inject(DomSanitizer);

  protected readonly clubeSlug = 'palmeiras';
  protected readonly title = signal('Dossiê do Futebol');
  protected readonly theme = signal<'light' | 'dark'>('light');

  protected readonly filtroOficial = signal<FiltroOficial>('todos');
  protected readonly temporadaSelecionada = signal<string>('');
  protected readonly mandoFiltro = signal<'' | 'casa' | 'fora'>('');
  protected readonly competicaoFiltro = signal<string>('');
  protected readonly buscaTexto = signal<string>('');
  protected readonly incluirSemPlacar = signal(false);
  protected readonly papelComissao = signal<'' | 'treinador' | 'presidente' | 'diretor'>('');
  protected readonly temporadaJogadores = signal<string>('');
  protected readonly buscaJogador = signal<string>('');
  protected readonly jogadorSelecionado = signal<JogadorFicha | null>(null);
  protected readonly abaAtiva = signal<AbaAtiva>('partidas');
  protected readonly mostrarAdmin = signal(false);

  protected readonly carregando = signal(true);
  protected readonly erroCarregamento = signal(false);

  protected readonly clube = signal<ClubeResumo | null>(null);
  protected readonly dashboard = signal<DashboardClube | null>(null);
  protected readonly partidas = signal<PartidaItem[]>([]);
  protected readonly totalPartidas = signal(0);
  protected readonly paginaPartidas = signal(1);
  protected readonly totalPaginasPartidas = computed(() =>
    Math.max(1, Math.ceil(this.totalPartidas() / 50))
  );
  protected readonly adversarios = signal<AdversarioResumo[]>([]);
  protected readonly conquistas = signal<ConquistaItem[]>([]);
  protected readonly jogadores = signal<JogadorResumo[]>([]);
  protected readonly torneios = signal<TorneioResumo[]>([]);
  protected readonly comissao = signal<PessoaClube[]>([]);
  protected readonly recordes = signal<RecordeItem[]>([]);
  protected readonly historia = signal<MarcoHistoricoItem[]>([]);
  protected readonly partidaSelecionada = signal<PartidaItem | null>(null);

  protected readonly comissaoFiltrada = computed(() => {
    const papel = this.papelComissao();
    const lista = this.comissao();
    return papel ? lista.filter((p) => p.papel === papel) : lista;
  });

  protected readonly maxGolsAno = computed(() => {
    const anos = this.dashboard()?.por_ano ?? [];
    return Math.max(1, ...anos.map((a) => Math.max(a.gols_pro, a.gols_contra)));
  });

  protected readonly donutDash = computed(() => {
    const stats = this.clube()?.estatisticas;
    const total = stats?.jogos || 0;
    const circunferencia = 2 * Math.PI * 54;
    if (!stats || total === 0) {
      return {
        circunferencia,
        vitoriasLen: 0,
        empatesLen: 0,
        derrotasLen: 0,
        vitoriasOffset: 0,
        empatesOffset: 0,
        derrotasOffset: 0,
      };
    }
    const vLen = (stats.vitorias / total) * circunferencia;
    const eLen = (stats.empates / total) * circunferencia;
    const dLen = (stats.derrotas / total) * circunferencia;
    return {
      circunferencia,
      vitoriasLen: vLen,
      empatesLen: eLen,
      derrotasLen: dLen,
      vitoriasOffset: 0,
      empatesOffset: -vLen,
      derrotasOffset: -(vLen + eLen),
    };
  });

  ngOnInit(): void {
    document.documentElement.setAttribute('data-theme', this.theme());
    this.carregarTudo();
  }

  protected toggleTheme(): void {
    const next = this.theme() === 'light' ? 'dark' : 'light';
    this.theme.set(next);
    document.documentElement.setAttribute('data-theme', next);
  }

  protected alternarAdmin(): void {
    this.mostrarAdmin.set(!this.mostrarAdmin());
  }

  protected selecionarAba(aba: AbaAtiva): void {
    this.abaAtiva.set(aba);
  }

  protected definirFiltroOficial(filtro: FiltroOficial): void {
    this.filtroOficial.set(filtro);
    this.paginaPartidas.set(1);
    this.carregarTudo();
  }

  protected alterarTemporada(temporada: string): void {
    this.temporadaSelecionada.set(temporada);
    this.paginaPartidas.set(1);
    this.carregarTudo();
  }

  protected filtrarPartidas(resetarPagina = true): void {
    if (resetarPagina) {
      this.paginaPartidas.set(1);
    }
    this.dossieService
      .listarPartidas(
        this.clubeSlug,
        this.filtroOficial(),
        this.temporadaSelecionada(),
        this.mandoFiltro(),
        this.buscaTexto(),
        this.incluirSemPlacar(),
        this.paginaPartidas(),
        this.competicaoFiltro()
      )
      .subscribe({
        next: (lista) => {
          this.partidas.set(lista.items);
          this.totalPartidas.set(lista.total);
          this.partidaSelecionada.set(lista.items[0] ?? null);
        },
      });
  }

  protected irParaPaginaPartidas(pagina: number): void {
    if (pagina < 1 || pagina > this.totalPaginasPartidas()) {
      return;
    }
    this.paginaPartidas.set(pagina);
    this.filtrarPartidas(false);
  }

  protected filtrarPorTorneio(competicaoId: number): void {
    this.competicaoFiltro.set(String(competicaoId));
    this.abaAtiva.set('partidas');
    this.filtrarPartidas(true);
  }

  protected selecionarPartida(partida: PartidaItem): void {
    this.jogadorSelecionado.set(null);
    this.partidaSelecionada.set(partida);
    this.dossieService.obterDetalhePartida(partida.id).subscribe({
      next: (detalhe) => this.partidaSelecionada.set(detalhe),
    });
  }

  protected filtrarJogadores(): void {
    this.dossieService
      .listarJogadores(this.clubeSlug, this.temporadaJogadores(), this.buscaJogador())
      .subscribe({
        next: (lista) => this.jogadores.set(lista),
      });
  }

  protected selecionarJogador(jogador: JogadorResumo): void {
    this.dossieService.obterFichaJogador(jogador.slug).subscribe({
      next: (ficha) => this.jogadorSelecionado.set(ficha),
    });
  }

  protected obterEmbedSeguro(url: string): SafeResourceUrl | null {
    const permitidos = ['https://www.youtube.com/embed/', 'https://www.scorebat.com/embed/'];
    if (!permitidos.some((prefixo) => url.startsWith(prefixo))) {
      return null;
    }
    return this.sanitizer.bypassSecurityTrustResourceUrl(url);
  }

  protected carregarTudo(): void {
    this.carregando.set(true);
    this.erroCarregamento.set(false);
    const oficial = this.filtroOficial();
    const temporada = this.temporadaSelecionada();

    forkJoin({
      clube: this.dossieService.obterClube(this.clubeSlug, oficial, temporada),
      dashboard: this.dossieService.obterDashboard(this.clubeSlug, oficial, temporada),
      partidas: this.dossieService.listarPartidas(
        this.clubeSlug,
        oficial,
        temporada,
        this.mandoFiltro(),
        this.buscaTexto(),
        this.incluirSemPlacar(),
        this.paginaPartidas(),
        this.competicaoFiltro()
      ),
      adversarios: this.dossieService.listarAdversarios(this.clubeSlug, oficial),
      conquistas: this.dossieService.listarConquistas(this.clubeSlug, oficial),
      jogadores: this.dossieService.listarJogadores(
        this.clubeSlug,
        this.temporadaJogadores(),
        this.buscaJogador()
      ),
      torneios: this.dossieService.listarTorneios(this.clubeSlug, oficial, temporada),
      comissao: this.dossieService.listarComissao(this.clubeSlug),
      recordes: this.dossieService.listarRecordes(this.clubeSlug),
      historia: this.dossieService.listarHistoria(this.clubeSlug),
    }).subscribe({
      next: (res) => {
        this.clube.set(res.clube);
        this.dashboard.set(res.dashboard);
        this.partidas.set(res.partidas.items);
        this.totalPartidas.set(res.partidas.total);
        this.adversarios.set(res.adversarios);
        this.conquistas.set(res.conquistas);
        this.jogadores.set(res.jogadores);
        this.torneios.set(res.torneios);
        this.comissao.set(res.comissao);
        this.recordes.set(res.recordes);
        this.historia.set(res.historia);
        this.partidaSelecionada.set(res.partidas.items[0] ?? null);
        this.carregando.set(false);
      },
      error: () => {
        this.erroCarregamento.set(true);
        this.carregando.set(false);
      },
    });
  }
}
