from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entidades import Clube, ClubeApelido, Estadio

APELIDOS_PALMEIRAS = [
    ("Sociedade Esportiva Palmeiras", "seed", None),
    ("SE Palmeiras", "seed", None),
    ("Palmeiras", "api_football", "121"),
    ("Palestra Itália", "historico", None),
    ("Palestra Italia", "historico", None),
]


def garantir_seed_palmeiras(db: Session) -> Clube:
    """Cria ou atualiza o cadastro base do Palmeiras e seus apelidos históricos."""
    estadio = db.scalar(select(Estadio).where(Estadio.nome == "Allianz Parque"))
    if not estadio:
        estadio = Estadio(
            nome="Allianz Parque",
            cidade="São Paulo",
            pais="Brasil",
            capacidade=43713,
        )
        db.add(estadio)
        db.flush()

    palmeiras = db.scalar(select(Clube).where(Clube.slug == "palmeiras"))
    if not palmeiras:
        palmeiras = Clube(
            slug="palmeiras",
            nome="Sociedade Esportiva Palmeiras",
            nome_curto="Palmeiras",
            sigla="PAL",
            pais="Brasil",
            cidade="São Paulo",
            fundacao_data=date(1914, 8, 26),
            estadio_principal_id=estadio.id,
            resumo_historia=(
                "Fundado em 26 de agosto de 1914 como Palestra Itália, "
                "passou a se chamar Sociedade Esportiva Palmeiras em 1942."
            ),
            ativo_no_portal=True,
            curado_manual=True,
        )
        db.add(palmeiras)
        db.flush()

    for nome_alt, fonte, codigo_ext in APELIDOS_PALMEIRAS:
        existente = db.scalar(
            select(ClubeApelido).where(
                ClubeApelido.clube_id == palmeiras.id,
                ClubeApelido.nome_alternativo == nome_alt,
            )
        )
        if not existente:
            db.add(
                ClubeApelido(
                    clube_id=palmeiras.id,
                    nome_alternativo=nome_alt,
                    fonte=fonte,
                    codigo_externo=codigo_ext,
                )
            )
    db.flush()
    return palmeiras
