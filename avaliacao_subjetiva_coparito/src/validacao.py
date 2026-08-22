"""Validação de qualidade de dados (DQ) e geração de resumos de auditoria."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Mapping

import numpy as np
import pandas as pd

from config.config_coparito import (
    CRITICAL_CRITERIA,
    QUALITATIVE_CRITERIA,
)


CAMPOS_OBRIGATORIOS_MINIMOS = ["tema_principal"]


def gerar_dq_resumo(
    df_bruto: pd.DataFrame,
    df_curado: pd.DataFrame,
    inconsistencias: list[dict],
    aliases_resolvidos: Mapping[str, str | None],
) -> pd.DataFrame:
    """Produz DataFrame de resumo da qualidade dos dados."""
    linhas_lidas = len(df_bruto)
    linhas_curadas = len(df_curado)

    # Duplicidades pela melhor chave
    chave = None
    for cand in ("id_avaliacao", "pergunta"):
        if cand in df_curado.columns and df_curado[cand].notna().sum() > 0:
            chave = cand
            break
    duplicidades = 0
    if chave is not None:
        duplicidades = int(df_curado.duplicated(subset=[chave]).sum())

    # Ausências por campo obrigatório
    ausencias = {}
    for c in CAMPOS_OBRIGATORIOS_MINIMOS:
        if c in df_curado.columns:
            ausencias[c] = int(df_curado[c].isna().sum())
        else:
            ausencias[c] = linhas_curadas

    # N/A por critério
    na_por_criterio = {}
    for c in QUALITATIVE_CRITERIA + [
        "qualidade_prompt",
        "complexidade_prompt",
        "tempo_resposta",
        "eficiencia_conversacional",
    ]:
        if c in df_curado.columns:
            na_por_criterio[c] = int(df_curado[c].isna().sum())

    resumo = {
        "linhas_lidas": linhas_lidas,
        "linhas_curadas": linhas_curadas,
        "duplicidades": duplicidades,
        "ausencias_obrigatorias": ausencias,
        "na_por_criterio": na_por_criterio,
        "textos_desconhecidos": len(inconsistencias),
        "colunas_faltantes": [
            campo for campo, col in aliases_resolvidos.items() if col is None
        ],
    }
    return pd.DataFrame([resumo])


def gerar_dq_inconsistencias(inconsistencias: list[dict]) -> pd.DataFrame:
    if not inconsistencias:
        return pd.DataFrame(columns=["indice", "campo", "valor_original", "tipo"])
    return pd.DataFrame(inconsistencias)


def gerar_etl_execucao_log(
    arquivo: str,
    aba: str,
    hash_arquivo: str | None,
    linhas_lidas: int,
    linhas_curadas: int,
    versao_regras: str,
    status: str,
    detalhes: Mapping[str, Any] | None = None,
) -> pd.DataFrame:
    linha = {
        "arquivo": arquivo,
        "aba": aba,
        "hash_sha256_origem": hash_arquivo,
        "linhas_lidas": int(linhas_lidas),
        "linhas_curadas": int(linhas_curadas),
        "versao_regras": versao_regras,
        "status": status,
        "executado_em_utc": datetime.now(timezone.utc).isoformat(),
        "detalhes": dict(detalhes) if detalhes else {},
    }
    return pd.DataFrame([linha])


def verificar_percentuais(resultados: Mapping[str, dict]) -> list[str]:
    """Confere se percentuais estão em [0,100] e IGQ5 em [0,5]. Retorna avisos."""
    avisos: list[str] = []
    for cod, r in resultados.items():
        v = r.get("resultado")
        if v is None:
            continue
        if isinstance(v, float) and np.isnan(v):
            continue
        if r.get("unidade") == "%" and not (0 <= v <= 100):
            avisos.append(f"{cod} fora do intervalo [0,100]: {v}")
        if cod == "IGQ5" and not (0 <= v <= 5):
            avisos.append(f"IGQ5 fora do intervalo [0,5]: {v}")
    return avisos
