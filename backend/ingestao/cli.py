import argparse
from pathlib import Path

from app.core.database import SessionLocal
from ingestao.api_football import sincronizar_temporada_api_football
from ingestao.importador_historico import importar_arquivo_historico
from ingestao.jogadores_perfil import enriquecer_perfis_jogadores
from ingestao.seed_palmeiras import garantir_seed_palmeiras
from ingestao.thesportsdb import enriquecer_escudos_thesportsdb
from ingestao.verdazzo import (
    importar_anos_verdazzo,
    importar_escalacoes_verdazzo,
    importar_jogadores_verdazzo,
    importar_tecnicos_verdazzo,
)
from ingestao.videos import sincronizar_videos_palmeiras
from ingestao.wikimedia import enriquecer_escudos_wikipedia


def main() -> None:
    parser = argparse.ArgumentParser(description="CLI de ingestão do Dossiê do Futebol")
    sub = parser.add_subparsers(dest="comando", required=True)

    sub.add_parser("seed", help="Garante o cadastro base do Palmeiras")

    p_hist = sub.add_parser("importar-historico", help="Importa JSON histórico")
    p_hist.add_argument("arquivo", type=Path)

    p_api = sub.add_parser("api-football", help="Sincroniza temporada via API-Football")
    p_api.add_argument("temporada", type=int)

    sub.add_parser("thesportsdb", help="Busca escudos faltantes no TheSportsDB")
    sub.add_parser("wikimedia", help="Busca escudos faltantes na Wikipedia/Wikimedia")

    p_verd = sub.add_parser("verdazzo", help="Importa todos os jogos do Palmeiras do Verdazzo")
    p_verd.add_argument("--inicio", type=int, default=1915)
    p_verd.add_argument("--fim", type=int, default=2026)

    p_vid = sub.add_parser("videos", help="Busca embeds de vídeos para partidas sem mídia")
    p_vid.add_argument("--limite", type=int, default=60)

    sub.add_parser("verdazzo-tecnicos", help="Importa estatísticas de treinadores do Verdazzo")
    sub.add_parser("verdazzo-jogadores", help="Importa ranking histórico de jogadores do Verdazzo")

    p_esc = sub.add_parser("verdazzo-escalacoes", help="Importa escalações das partidas")
    p_esc.add_argument("--inicio", type=int, default=2025)
    p_esc.add_argument("--fim", type=int, default=2026)
    p_esc.add_argument("--limite", type=int, default=160)

    p_perf = sub.add_parser("enriquecer-jogadores", help="Busca posição, idade, altura e peso")
    p_perf.add_argument("--limite", type=int, default=60)

    args = parser.parse_args()
    with SessionLocal() as db:
        if args.comando == "seed":
            clube = garantir_seed_palmeiras(db)
            db.commit()
            print(f"Seed garantido: {clube.nome} (id={clube.id})")
        elif args.comando == "importar-historico":
            resumo = importar_arquivo_historico(db, args.arquivo)
            print(
                f"Importação concluída: inseridos={resumo.inseridos}, "
                f"atualizados={resumo.atualizados}, ignorados_curados={resumo.ignorados_curados}"
            )
        elif args.comando == "api-football":
            resumo = sincronizar_temporada_api_football(db, temporada=args.temporada)
            print(
                f"API-Football concluída: inseridos={resumo.inseridos}, "
                f"atualizados={resumo.atualizados}, ignorados_curados={resumo.ignorados_curados}"
            )
        elif args.comando == "thesportsdb":
            resumo = enriquecer_escudos_thesportsdb(db)
            print(f"TheSportsDB concluído: escudos atualizados={resumo.atualizados}")
        elif args.comando == "wikimedia":
            resumo = enriquecer_escudos_wikipedia(db)
            print(f"Wikipedia/Wikimedia concluído: escudos atualizados={resumo.atualizados}")
        elif args.comando == "verdazzo":
            resumo = importar_anos_verdazzo(db, ano_inicio=args.inicio, ano_fim=args.fim)
            print(
                f"Verdazzo ({args.inicio}..{args.fim}) concluído: "
                f"inseridos={resumo.inseridos}, atualizados={resumo.atualizados}, "
                f"ignorados_curados={resumo.ignorados_curados}"
            )
        elif args.comando == "videos":
            resumo = sincronizar_videos_palmeiras(db, limite_verdazzo=args.limite)
            print(f"Vídeos concluído: inseridos={resumo.inseridos}")
        elif args.comando == "verdazzo-tecnicos":
            resumo = importar_tecnicos_verdazzo(db)
            print(
                f"Treinadores Verdazzo concluído: inseridos={resumo.inseridos}, "
                f"atualizados={resumo.atualizados}"
            )
        elif args.comando == "verdazzo-jogadores":
            resumo = importar_jogadores_verdazzo(db)
            print(f"Jogadores Verdazzo concluído: atualizados={resumo.atualizados}")
        elif args.comando == "verdazzo-escalacoes":
            resumo = importar_escalacoes_verdazzo(
                db, ano_inicio=args.inicio, ano_fim=args.fim, limite=args.limite
            )
            print(
                f"Escalações ({args.inicio}..{args.fim}) concluído: "
                f"inseridos={resumo.inseridos}, atualizados={resumo.atualizados}"
            )
        elif args.comando == "enriquecer-jogadores":
            resumo = enriquecer_perfis_jogadores(db, limite=args.limite)
            print(f"Perfis de jogadores atualizados={resumo.atualizados}")


if __name__ == "__main__":
    main()
