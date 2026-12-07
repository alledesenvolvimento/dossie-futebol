import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { App } from './app';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  function responderCargaInicial(httpMock: HttpTestingController, params = ''): void {
    const q = params ? `?${params}` : '';
    httpMock.expectOne(`/api/clubes/palmeiras${q}`).flush({
      id: 1,
      slug: 'palmeiras',
      nome: 'Sociedade Esportiva Palmeiras',
      nome_curto: 'Palmeiras',
      sigla: 'PAL',
      pais: 'Brasil',
      cidade: 'São Paulo',
      fundacao_data: '1914-08-26',
      escudo_url: null,
      resumo_historia: null,
      estatisticas: {
        jogos: 3,
        vitorias: 2,
        empates: 1,
        derrotas: 0,
        gols_pro: 6,
        gols_contra: 3,
        saldo_gols: 3,
        aproveitamento_pct: 77.78,
        titulos_total: 2,
      },
    });
    httpMock.expectOne(`/api/clubes/palmeiras/dashboard${q}`).flush({
      temporadas_disponiveis: ['1999', '1951', '1915'],
      por_ano: [
        {
          temporada: '1999',
          jogos: 1,
          vitorias: 1,
          empates: 0,
          derrotas: 0,
          gols_pro: 2,
          gols_contra: 1,
          aproveitamento_pct: 100,
        },
      ],
      por_mando: [
        {
          mando: 'Casa',
          jogos: 1,
          vitorias: 1,
          empates: 0,
          derrotas: 0,
          aproveitamento_pct: 100,
        },
      ],
      por_categoria: [{ categoria: 'copa', oficial: true, jogos: 1, vitorias: 1, gols_pro: 2 }],
    });
    httpMock
      .expectOne((req) => req.url === '/api/clubes/palmeiras/partidas')
      .flush({
        items: [
          {
            id: 1,
            data_partida: '1999-06-16',
            hora_partida: '21:40:00',
            competicao_nome: 'Copa Libertadores da América',
            competicao_oficial: true,
            categoria: 'copa',
            temporada: '1999',
            estadio_nome: 'Palestra Itália',
            mandante_id: 1,
            mandante_nome: 'Palmeiras',
            mandante_slug: 'palmeiras',
            visitante_id: 2,
            visitante_nome: 'Deportivo Cali',
            visitante_slug: 'deportivo-cali',
            gols_mandante: 2,
            gols_visitante: 1,
            penaltis_mandante: 4,
            penaltis_visitante: 3,
            status: 'finalizada',
            publico: 32000,
            observacoes_curadas: 'Primeiro título da Libertadores.',
            midias: [],
          },
        ],
        total: 1,
        pagina: 1,
        tamanho_pagina: 50,
      });
    httpMock.expectOne('/api/clubes/palmeiras/adversarios').flush([]);
    httpMock.expectOne('/api/clubes/palmeiras/conquistas').flush([]);
    httpMock.expectOne('/api/clubes/palmeiras/jogadores').flush([]);
    httpMock.expectOne(`/api/clubes/palmeiras/torneios${q}`).flush([]);
    httpMock.expectOne('/api/clubes/palmeiras/comissao').flush([]);
    httpMock.expectOne('/api/clubes/palmeiras/recordes').flush([]);
    httpMock.expectOne('/api/clubes/palmeiras/historia').flush([]);
  }

  it('deve exibir os dashboards logo na pagina inicial do Palmeiras', async () => {
    const httpMock = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(App);
    fixture.detectChanges();

    responderCargaInicial(httpMock);
    await fixture.whenStable();
    fixture.detectChanges();

    const compiled = fixture.nativeElement as HTMLElement;
    expect(compiled.textContent).toContain('Sociedade Esportiva Palmeiras');
    expect(compiled.textContent).toContain('Aproveitamento por Ano / Temporada');
    expect(compiled.textContent).toContain('Gols Pró vs Gols Contra por Ano');
    expect(compiled.textContent).toContain('Resultados & Mando');
    expect(compiled.textContent).toContain('Deportivo Cali');
    httpMock.verify();
  });
});
