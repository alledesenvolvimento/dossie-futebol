import re
import unicodedata


def gerar_slug(texto: str) -> str:
    """Converte um nome livre em slug ASCII minúsculo separado por hífens."""
    normalizado = unicodedata.normalize("NFKD", texto)
    sem_acentos = "".join(ch for ch in normalizado if not unicodedata.combining(ch))
    limpo = re.sub(r"[^a-zA-Z0-9]+", "-", sem_acentos.lower()).strip("-")
    return limpo or "item"


def normalizar_nome_entidade(nome: str) -> str:
    """Normaliza espaços e capitalização básica para comparação de nomes."""
    return " ".join(nome.strip().split())
