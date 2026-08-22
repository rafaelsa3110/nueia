"""Transformações do DataFrame: normalização de escalas e colunas derivadas."""

from __future__ import annotations

from typing import Mapping

import numpy as np
import pandas as pd

from config.config_coparito import (
    CRITICAL_CRITERIA,
    EFFICIENCY_MAP,
    IGQ5_WEIGHTS,
    PROMPT_COMPLEXITY_MAP,
    PROMPT_QUALITY_MAP,
    QUALITATIVE_CRITERIA,
    QUALITY_SCALE_FALLBACK,
    QUALITY_SCALE_MAP,
    RESPONSE_TIME_MAP,
)
from src.utilitarios import is_desconhecido, mapear_escala


QUALITY_MAP_MERGED = {**QUALITY_SCALE_MAP, **QUALITY_SCALE_FALLBACK}


def normalizar_escala_qualidade(valor: object) -> float:
    """Normaliza escala 1..5. NaN indica N/A ou desconhecido."""
    n = mapear_escala(valor, QUALITY_MAP_MERGED)
    if n is None:
        return np.nan
    return float(n)


def normalizar_qualidade_prompt(valor: object) -> float:
    n = mapear_escala(valor, PROMPT_QUALITY_MAP)
    return np.nan if n is None else float(n)


def normalizar_complexidade_prompt(valor: object) -> float:
    n = mapear_escala(valor, PROMPT_COMPLEXITY_MAP)
    return np.nan if n is None else float(n)


def normalizar_tempo_resposta(valor: object) -> float:
    n = mapear_escala(valor, RESPONSE_TIME_MAP)
    return np.nan if n is None else float(n)


def normalizar_eficiencia(valor: object) -> float:
    n = mapear_escala(valor, EFFICIENCY_MAP)
    return np.nan if n is None else float(n)


def _classificar_valor(valor: object, mapa: Mapping[str, float]) -> str:
    """Classifica um valor como 'vazio', 'valido' ou 'desconhecido'."""
    resultado = mapear_escala(valor, mapa)
    if resultado is None:
        return "vazio_ou_na"
    if is_desconhecido(resultado):
        return "texto_desconhecido"
    return "valido"


def preparar_dataframe_curado(
    df_canonico: pd.DataFrame,
    aliases_resolvidos: Mapping[str, str | None],
) -> tuple[pd.DataFrame, list[dict]]:
    """Aplica normalização de escalas e produz DataFrame curado + inconsistências.

    Preserva a coluna original (`<campo>_original`) e cria a coluna numérica
    normalizada com o nome do campo lógico.
    """
    df = df_canonico.copy()
    inconsistencias: list[dict] = []

    def aplicar(campo_logico: str, mapa: Mapping[str, float]) -> None:
        coluna_origem = aliases_resolvidos.get(campo_logico)
        if not coluna_origem or coluna_origem not in df.columns:
            df[campo_logico] = np.nan
            df[f"{campo_logico}_original"] = np.nan
            return
        original = df[coluna_origem]
        df[f"{campo_logico}_original"] = original
        df[campo_logico] = original.map(lambda v: mapear_escala(v, mapa))
        # Marca desconhecidos como NaN mas registra ocorrências
        for idx, val in original.items():
            classif = _classificar_valor(val, mapa)
            if classif == "texto_desconhecido":
                inconsistencias.append(
                    {
                        "indice": int(idx) if isinstance(idx, (int, np.integer)) else str(idx),
                        "campo": campo_logico,
                        "valor_original": str(val),
                        "tipo": "texto_desconhecido",
                    }
                )
                df.at[idx, campo_logico] = np.nan
            elif classif == "valido":
                pass
        # Converte para float garantindo NaN para None
        df[campo_logico] = pd.to_numeric(df[campo_logico], errors="coerce")

    # Campos qualitativos escala 1..5
    for c in QUALITATIVE_CRITERIA:
        aplicar(c, QUALITY_MAP_MERGED)

    # Prompt / complexidade / tempo / eficiência
    aplicar("qualidade_prompt", PROMPT_QUALITY_MAP)
    aplicar("complexidade_prompt", PROMPT_COMPLEXITY_MAP)
    aplicar("tempo_resposta", RESPONSE_TIME_MAP)
    aplicar("eficiencia_conversacional", EFFICIENCY_MAP)

    # Campos textuais preservados
    for campo in ["id_avaliacao", "avaliador", "tema_principal", "pergunta",
                  "necessita_melhoria", "comentarios", "comentarios_nueia"]:
        coluna_origem = aliases_resolvidos.get(campo)
        if coluna_origem and coluna_origem in df.columns:
            df[campo] = df[coluna_origem]
        else:
            df[campo] = np.nan

    # Garante tipo string para colunas textuais evitar mistura de tipos no Parquet
    for campo in ["avaliador", "tema_principal", "pergunta",
                  "necessita_melhoria", "comentarios", "comentarios_nueia"]:
        if campo in df.columns:
            df[campo] = df[campo].where(df[campo].notna(), None).astype("string")

    # Colunas derivadas
    df = _adicionar_derivadas(df)
    return df, inconsistencias


def _adicionar_derivadas(df: pd.DataFrame) -> pd.DataFrame:
    """Adiciona colunas derivadas por resposta."""
    # IGQ5 por resposta (com renormalização dos pesos)
    df["igq5_resposta"] = df.apply(_igq5_por_linha, axis=1)

    # Falha crítica
    motivos_serie = df.apply(_motivos_falha_por_linha, axis=1)
    df["motivos_falha_critica"] = motivos_serie
    df["falha_critica"] = motivos_serie.map(lambda lst: len(lst) > 0)

    # Critérios com nota <= 3 aplicáveis => backlog
    def _criterios_backlog(row: pd.Series) -> list[str]:
        crit: list[str] = []
        for c in QUALITATIVE_CRITERIA:
            v = row.get(c)
            if pd.notna(v) and v <= 3:
                crit.append(c)
        return crit

    backlog_serie = df.apply(_criterios_backlog, axis=1)
    df["criterios_backlog"] = backlog_serie
    df["gera_backlog"] = backlog_serie.map(lambda lst: len(lst) > 0)

    # possui_nota_3 e possui_nota_1_ou_2
    df["possui_nota_3"] = df.apply(
        lambda r: any(pd.notna(r.get(c)) and r.get(c) == 3 for c in QUALITATIVE_CRITERIA),
        axis=1,
    )
    df["possui_nota_1_ou_2"] = df.apply(
        lambda r: any(pd.notna(r.get(c)) and r.get(c) in (1, 2) for c in QUALITATIVE_CRITERIA),
        axis=1,
    )

    # Quantidade de critérios aplicáveis (não N/A)
    df["quantidade_criterios_aplicaveis"] = df.apply(
        lambda r: int(sum(pd.notna(r.get(c)) for c in QUALITATIVE_CRITERIA)),
        axis=1,
    )
    df["linha_valida_para_igq5"] = df["igq5_resposta"].notna()
    df["linha_valida_para_tra"] = df["quantidade_criterios_aplicaveis"] > 0

    # Resposta aceitável: todos critérios aplicáveis >=3 e sem falha crítica
    def _aceitavel(row: pd.Series) -> bool:
        if not row["linha_valida_para_tra"]:
            return False
        if row["falha_critica"]:
            return False
        for c in QUALITATIVE_CRITERIA:
            v = row.get(c)
            if pd.notna(v) and v < 3:
                return False
        return True

    df["resposta_aceitavel"] = df.apply(_aceitavel, axis=1)
    return df


def _igq5_por_linha(row: pd.Series) -> float:
    """Calcula IGQ5 por resposta com renormalização de pesos.

    Retorna NaN quando não há critério aplicável.
    """
    soma_ponderada = 0.0
    soma_pesos = 0.0
    for criterio, peso in IGQ5_WEIGHTS.items():
        v = row.get(criterio)
        if pd.notna(v):
            soma_ponderada += float(v) * peso
            soma_pesos += peso
    if soma_pesos <= 0:
        return float("nan")
    return soma_ponderada / soma_pesos


def _motivos_falha_por_linha(row: pd.Series) -> list[str]:
    """Retorna lista de critérios críticos que geraram falha crítica."""
    motivos: list[str] = []
    for c in CRITICAL_CRITERIA:
        v = row.get(c)
        if pd.notna(v) and v in (1, 2):
            motivos.append(c)
    return motivos
