"""Funções utilitárias para normalização textual, escalas e canonicalização.

Este módulo não conhece regras de negócio — apenas manipulações genéricas.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path
from typing import Mapping


def remover_acentos(texto: str) -> str:
    """Remove acentuação preservando o restante dos caracteres."""
    if texto is None:
        return ""
    forma_nfkd = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in forma_nfkd if not unicodedata.combining(c))


def normalizar_texto(texto: object) -> str:
    """Normaliza um texto para comparação: minúsculo, sem acento e sem excessos."""
    if texto is None:
        return ""
    s = str(texto)
    # Remove caracteres invisíveis/controle mais comuns
    s = s.replace("\u00a0", " ").replace("\u200b", " ")
    s = re.sub(r"[\r\n\t]+", " ", s)
    s = remover_acentos(s).lower().strip()
    s = re.sub(r"\s+", " ", s)
    return s


def para_snake_case(texto: object) -> str:
    """Converte cabeçalho em snake_case canônico."""
    base = normalizar_texto(texto)
    base = re.sub(r"[^a-z0-9]+", "_", base)
    base = base.strip("_")
    return base or "coluna_sem_nome"


def hash_arquivo_sha256(caminho: str | Path, chunk: int = 65536) -> str | None:
    """Calcula SHA-256 do arquivo. Retorna None quando o arquivo não existe."""
    p = Path(caminho)
    if not p.exists() or not p.is_file():
        return None
    h = hashlib.sha256()
    with p.open("rb") as f:
        for bloco in iter(lambda: f.read(chunk), b""):
            h.update(bloco)
    return h.hexdigest()


def mapear_escala(valor: object, mapa: Mapping[str, float]) -> float | None:
    """Mapeia um valor textual/numérico para um número via `mapa` normalizado.

    - Retorna `None` (interpretado como NaN) quando o valor for N/A.
    - Retorna o número mapeado quando encontrado no dicionário.
    - Retorna `float("nan")` como sentinela desconhecida (identificável via
      `is_desconhecido`) quando o texto for não vazio, não N/A e não mapeado.
    """
    from math import nan

    if valor is None:
        return None
    # Números diretos (int/float)
    if isinstance(valor, (int, float)):
        try:
            import math

            if isinstance(valor, float) and math.isnan(valor):
                return None
        except Exception:
            pass
        return float(valor)

    texto = normalizar_texto(valor)
    # Importa NA_TOKENS de forma tardia para evitar ciclo
    from config.config_coparito import NA_TOKENS

    if texto in NA_TOKENS:
        return None
    if texto in mapa:
        return mapa[texto]
    # tenta match parcial pelo prefixo "N - ..."
    for chave, num in mapa.items():
        if texto == normalizar_texto(chave):
            return num
    # Se apenas dígito solto
    if texto.isdigit() and texto in {"0", "1", "2", "3", "4", "5"}:
        try:
            return float(texto)
        except ValueError:
            return nan
    return nan  # sentinela: desconhecido


def is_desconhecido(valor: float | None) -> bool:
    """Indica se `mapear_escala` retornou o sentinela NaN de desconhecido."""
    if valor is None:
        return False
    try:
        import math

        return isinstance(valor, float) and math.isnan(valor)
    except Exception:
        return False
