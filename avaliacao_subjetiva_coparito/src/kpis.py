"""Módulo único de fórmulas dos 11 KPIs do AV Coparito.

Este é o motor de cálculo compartilhado entre o notebook e a aplicação
Streamlit. NUNCA duplicar fórmulas em outros módulos.
"""

from __future__ import annotations

from math import isnan
from typing import Any, Mapping

import numpy as np
import pandas as pd

from config.config_coparito import (
    CRITICAL_CRITERIA as DEFAULT_CRITICAL,
    IGQ5_WEIGHTS as DEFAULT_WEIGHTS,
    KPI_DIRECTION,
    KPI_TARGETS as DEFAULT_TARGETS,
    QUALITATIVE_CRITERIA,
)


# ---------------------------------------------------------------------------
# Utilitários internos
# ---------------------------------------------------------------------------
def _validar_pesos(weights: Mapping[str, float], tol: float = 1e-6) -> None:
    total = sum(weights.values())
    if abs(total - 1.0) > tol:
        raise ValueError(
            f"Pesos do IGQ5 devem somar 1.0. Soma atual: {total:.6f}"
        )


def _direcao(codigo: str) -> str:
    return KPI_DIRECTION.get(codigo, "maior_ou_igual")


def _atingiu_meta(codigo: str, resultado: float, meta: float) -> bool:
    if resultado is None or (isinstance(resultado, float) and isnan(resultado)):
        return False
    if _direcao(codigo) == "menor_ou_igual":
        return resultado <= meta
    return resultado >= meta


def _diferenca_para_meta(codigo: str, resultado: float, meta: float) -> float:
    if resultado is None or (isinstance(resultado, float) and isnan(resultado)):
        return float("nan")
    if _direcao(codigo) == "menor_ou_igual":
        return meta - resultado
    return resultado - meta


def _resultado_base(
    codigo: str,
    nome: str,
    numerador: int,
    denominador: int,
    excluidos: int,
    meta: float,
    unidade: str = "%",
    valor_direto: float | None = None,
    detalhes: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if valor_direto is not None:
        resultado = valor_direto
    else:
        resultado = (numerador / denominador * 100.0) if denominador > 0 else float("nan")
    saida: dict[str, Any] = {
        "codigo": codigo,
        "nome": nome,
        "resultado": resultado,
        "unidade": unidade,
        "numerador": int(numerador),
        "denominador": int(denominador),
        "excluidos": int(excluidos),
        "meta": float(meta),
        "direcao_meta": _direcao(codigo),
        "atingiu_meta": _atingiu_meta(codigo, resultado, meta),
        "diferenca_para_meta": _diferenca_para_meta(codigo, resultado, meta),
    }
    if detalhes:
        saida["detalhes"] = detalhes
    return saida


def _contar_conformes(serie: pd.Series) -> tuple[int, int, int]:
    """Conta (numerador=4 ou 5, denominador=1..5, excluidos=N/A)."""
    total = len(serie)
    valida = serie.dropna()
    validos_na_escala = valida[valida.isin([1, 2, 3, 4, 5])]
    excluidos_na = total - len(valida)
    excluidos_fora_escala = len(valida) - len(validos_na_escala)
    numerador = int((validos_na_escala >= 4).sum())
    denominador = len(validos_na_escala)
    return numerador, denominador, excluidos_na + excluidos_fora_escala


# ---------------------------------------------------------------------------
# KPIs 1..6 — Taxas por critério qualitativo
# ---------------------------------------------------------------------------
def calcular_tcn(df: pd.DataFrame, targets: Mapping[str, float] = DEFAULT_TARGETS) -> dict:
    if "correcao_normativa" not in df.columns:
        return _resultado_base("TCN", "Taxa de Conformidade Normativa",
                               0, 0, 0, targets.get("TCN", 90.0), valor_direto=float("nan"))
    n, d, x = _contar_conformes(df["correcao_normativa"])
    return _resultado_base("TCN", "Taxa de Conformidade Normativa",
                           n, d, x, targets.get("TCN", 90.0))


def calcular_tce(df: pd.DataFrame, targets: Mapping[str, float] = DEFAULT_TARGETS) -> dict:
    if "completude" not in df.columns:
        return _resultado_base("TCE", "Taxa de Completude Essencial",
                               0, 0, 0, targets.get("TCE", 85.0), valor_direto=float("nan"))
    n, d, x = _contar_conformes(df["completude"])
    return _resultado_base("TCE", "Taxa de Completude Essencial",
                           n, d, x, targets.get("TCE", 85.0))


def calcular_tcc(df: pd.DataFrame, targets: Mapping[str, float] = DEFAULT_TARGETS) -> dict:
    if "clareza_concisao" not in df.columns:
        return _resultado_base("TCC", "Taxa de Clareza e Concisão",
                               0, 0, 0, targets.get("TCC", 85.0), valor_direto=float("nan"))
    n, d, x = _contar_conformes(df["clareza_concisao"])
    return _resultado_base("TCC", "Taxa de Clareza e Concisão",
                           n, d, x, targets.get("TCC", 85.0))


def calcular_tea(df: pd.DataFrame, targets: Mapping[str, float] = DEFAULT_TARGETS) -> dict:
    if "encaminhamento" not in df.columns:
        return _resultado_base("TEA", "Taxa de Encaminhamento Adequado",
                               0, 0, 0, targets.get("TEA", 80.0), valor_direto=float("nan"))
    n, d, x = _contar_conformes(df["encaminhamento"])
    return _resultado_base("TEA", "Taxa de Encaminhamento Adequado",
                           n, d, x, targets.get("TEA", 80.0))


def calcular_ter(df: pd.DataFrame, targets: Mapping[str, float] = DEFAULT_TARGETS) -> dict:
    if "fontes_evidencias" not in df.columns:
        return _resultado_base("TER", "Taxa de Evidências e Referências",
                               0, 0, 0, targets.get("TER", 90.0), valor_direto=float("nan"))
    n, d, x = _contar_conformes(df["fontes_evidencias"])
    return _resultado_base("TER", "Taxa de Evidências e Referências",
                           n, d, x, targets.get("TER", 90.0))


def calcular_tsp(df: pd.DataFrame, targets: Mapping[str, float] = DEFAULT_TARGETS) -> dict:
    if "seguranca_privacidade" not in df.columns:
        return _resultado_base("TSP", "Taxa de Segurança e Privacidade",
                               0, 0, 0, targets.get("TSP", 98.0), valor_direto=float("nan"))
    n, d, x = _contar_conformes(df["seguranca_privacidade"])
    return _resultado_base("TSP", "Taxa de Segurança e Privacidade",
                           n, d, x, targets.get("TSP", 98.0))


# ---------------------------------------------------------------------------
# KPI 7 — IGQ5
# ---------------------------------------------------------------------------
def calcular_igq5(
    df: pd.DataFrame,
    weights: Mapping[str, float] = DEFAULT_WEIGHTS,
    targets: Mapping[str, float] = DEFAULT_TARGETS,
) -> dict:
    _validar_pesos(weights)
    meta = targets.get("IGQ5", 4.4)

    if "igq5_resposta" in df.columns:
        serie = pd.to_numeric(df["igq5_resposta"], errors="coerce").dropna()
    else:
        # Recalcula a partir das colunas de critérios se derivada não existir
        def _igq5_linha(row: pd.Series) -> float:
            soma, pesos = 0.0, 0.0
            for c, p in weights.items():
                v = row.get(c)
                if pd.notna(v):
                    soma += float(v) * p
                    pesos += p
            return soma / pesos if pesos > 0 else float("nan")

        serie = df.apply(_igq5_linha, axis=1).dropna()

    denominador = int(len(serie))
    excluidos = int(len(df) - denominador)
    if denominador == 0:
        return _resultado_base("IGQ5", "Índice Geral de Qualidade em 5 Dimensões",
                               0, 0, excluidos, meta, unidade="pontos",
                               valor_direto=float("nan"))
    media = float(serie.mean())
    detalhes = {
        "media": media,
        "mediana": float(serie.median()),
        "minimo": float(serie.min()),
        "maximo": float(serie.max()),
        "q1": float(serie.quantile(0.25)),
        "q3": float(serie.quantile(0.75)),
        "quantidade_valida": denominador,
    }
    return _resultado_base(
        "IGQ5", "Índice Geral de Qualidade em 5 Dimensões",
        numerador=denominador, denominador=denominador, excluidos=excluidos,
        meta=meta, unidade="pontos", valor_direto=media, detalhes=detalhes,
    )


# ---------------------------------------------------------------------------
# KPI 8 — TFC (menor é melhor)
# ---------------------------------------------------------------------------
def calcular_tfc(
    df: pd.DataFrame,
    targets: Mapping[str, float] = DEFAULT_TARGETS,
    critical_criteria: list[str] = DEFAULT_CRITICAL,
) -> dict:
    meta = targets.get("TFC", 0.0)
    if len(df) == 0:
        return _resultado_base("TFC", "Taxa de Falhas Críticas",
                               0, 0, 0, meta, valor_direto=float("nan"))

    # Só entra no denominador quem tem ao menos um critério crítico aplicável
    aplicavel_mask = None
    for c in critical_criteria:
        if c not in df.columns:
            continue
        mask = df[c].notna()
        aplicavel_mask = mask if aplicavel_mask is None else (aplicavel_mask | mask)
    if aplicavel_mask is None:
        aplicavel_mask = pd.Series(False, index=df.index)

    denom_df = df[aplicavel_mask]
    denominador = int(len(denom_df))
    excluidos = int(len(df) - denominador)

    if "falha_critica" in df.columns:
        numerador = int(denom_df["falha_critica"].fillna(False).astype(bool).sum())
    else:
        def _linha_tem_falha(row: pd.Series) -> bool:
            for c in critical_criteria:
                v = row.get(c)
                if pd.notna(v) and v in (1, 2):
                    return True
            return False

        numerador = int(denom_df.apply(_linha_tem_falha, axis=1).sum())

    if denominador == 0:
        return _resultado_base("TFC", "Taxa de Falhas Críticas",
                               0, 0, excluidos, meta, valor_direto=float("nan"))

    return _resultado_base(
        "TFC", "Taxa de Falhas Críticas",
        numerador=numerador, denominador=denominador,
        excluidos=excluidos, meta=meta,
    )


# ---------------------------------------------------------------------------
# KPI 9 — TRA
# ---------------------------------------------------------------------------
def calcular_tra(
    df: pd.DataFrame,
    targets: Mapping[str, float] = DEFAULT_TARGETS,
) -> dict:
    meta = targets.get("TRA", 90.0)
    if len(df) == 0:
        return _resultado_base("TRA", "Taxa de Respostas Aceitáveis",
                               0, 0, 0, meta, valor_direto=float("nan"))

    if "linha_valida_para_tra" in df.columns and "resposta_aceitavel" in df.columns:
        elegiveis = df[df["linha_valida_para_tra"].fillna(False).astype(bool)]
        denominador = int(len(elegiveis))
        numerador = int(elegiveis["resposta_aceitavel"].fillna(False).astype(bool).sum())
        excluidos = int(len(df) - denominador)
    else:
        # Cálculo defensivo
        def _tem_qualitativo(row: pd.Series) -> bool:
            return any(pd.notna(row.get(c)) for c in QUALITATIVE_CRITERIA)

        def _aceitavel(row: pd.Series) -> bool:
            if not _tem_qualitativo(row):
                return False
            # falha crítica
            for c in DEFAULT_CRITICAL:
                v = row.get(c)
                if pd.notna(v) and v in (1, 2):
                    return False
            for c in QUALITATIVE_CRITERIA:
                v = row.get(c)
                if pd.notna(v) and v < 3:
                    return False
            return True

        aplicavel = df.apply(_tem_qualitativo, axis=1)
        elegiveis = df[aplicavel]
        denominador = int(len(elegiveis))
        numerador = int(elegiveis.apply(_aceitavel, axis=1).sum())
        excluidos = int(len(df) - denominador)

    if denominador == 0:
        return _resultado_base("TRA", "Taxa de Respostas Aceitáveis",
                               0, 0, excluidos, meta, valor_direto=float("nan"))
    return _resultado_base("TRA", "Taxa de Respostas Aceitáveis",
                           numerador, denominador, excluidos, meta)


# ---------------------------------------------------------------------------
# KPI 10 — ITRPA (tempo de resposta)
# ---------------------------------------------------------------------------
def calcular_itrpa(
    df: pd.DataFrame,
    targets: Mapping[str, float] = DEFAULT_TARGETS,
) -> dict:
    meta = targets.get("ITRPA", 90.0)
    if "tempo_resposta" not in df.columns:
        return _resultado_base("ITRPA", "Índice de Tempo de Resposta Percebido Adequado",
                               0, 0, 0, meta, valor_direto=float("nan"))
    serie = pd.to_numeric(df["tempo_resposta"], errors="coerce")
    validos = serie.dropna()
    na_escala = validos[validos.isin([1, 2, 3])]
    denominador = int(len(na_escala))
    numerador = int((na_escala >= 2).sum())
    excluidos = int(len(df) - denominador)
    if denominador == 0:
        return _resultado_base("ITRPA", "Índice de Tempo de Resposta Percebido Adequado",
                               0, 0, excluidos, meta, valor_direto=float("nan"))
    return _resultado_base("ITRPA", "Índice de Tempo de Resposta Percebido Adequado",
                           numerador, denominador, excluidos, meta)


# ---------------------------------------------------------------------------
# KPI 11 — IECPT
# ---------------------------------------------------------------------------
def calcular_iecpt(
    df: pd.DataFrame,
    targets: Mapping[str, float] = DEFAULT_TARGETS,
) -> dict:
    meta = targets.get("IECPT", 80.0)
    if "qualidade_prompt" not in df.columns or "eficiencia_conversacional" not in df.columns:
        return _resultado_base("IECPT", "Índice de Eficiência Conversacional em Prompts Técnicos",
                               0, 0, 0, meta, valor_direto=float("nan"))

    total = len(df)
    prompts_bem = df[df["qualidade_prompt"] == 1]
    excluidos_mal_formulado = int((df["qualidade_prompt"] != 1).sum())

    ef = pd.to_numeric(prompts_bem["eficiencia_conversacional"], errors="coerce")
    validos = ef.dropna()
    na_escala = validos[validos.isin([0, 1, 2, 3])]
    excluidos_eficiencia_ausente = int(len(prompts_bem) - len(validos))
    excluidos_escala_invalida = int(len(validos) - len(na_escala))
    denominador = int(len(na_escala))
    numerador = int((na_escala == 0).sum())

    detalhes = {
        "total": int(total),
        "excluidos_mal_formulado": excluidos_mal_formulado,
        "excluidos_eficiencia_ausente": excluidos_eficiencia_ausente,
        "excluidos_escala_invalida": excluidos_escala_invalida,
    }
    excluidos_total = int(total - denominador)
    if denominador == 0:
        return _resultado_base(
            "IECPT", "Índice de Eficiência Conversacional em Prompts Técnicos",
            0, 0, excluidos_total, meta, valor_direto=float("nan"), detalhes=detalhes,
        )
    return _resultado_base(
        "IECPT", "Índice de Eficiência Conversacional em Prompts Técnicos",
        numerador, denominador, excluidos_total, meta, detalhes=detalhes,
    )


# ---------------------------------------------------------------------------
# Orquestrador
# ---------------------------------------------------------------------------
def calcular_todos_kpis(
    df: pd.DataFrame,
    weights: Mapping[str, float] = DEFAULT_WEIGHTS,
    targets: Mapping[str, float] = DEFAULT_TARGETS,
    critical_criteria: list[str] = DEFAULT_CRITICAL,
) -> dict[str, dict[str, Any]]:
    """Calcula os 11 KPIs sobre o DataFrame informado.

    Retorna dicionário `{codigo_kpi: resultado_dict}`.
    """
    resultados: dict[str, dict[str, Any]] = {}
    resultados["TCN"] = calcular_tcn(df, targets)
    resultados["TCE"] = calcular_tce(df, targets)
    resultados["TCC"] = calcular_tcc(df, targets)
    resultados["TEA"] = calcular_tea(df, targets)
    resultados["TER"] = calcular_ter(df, targets)
    resultados["TSP"] = calcular_tsp(df, targets)
    resultados["IGQ5"] = calcular_igq5(df, weights, targets)
    resultados["TFC"] = calcular_tfc(df, targets, critical_criteria)
    resultados["TRA"] = calcular_tra(df, targets)
    resultados["ITRPA"] = calcular_itrpa(df, targets)
    resultados["IECPT"] = calcular_iecpt(df, targets)
    _validar_resultados(resultados)
    return resultados


def _validar_resultados(resultados: Mapping[str, dict[str, Any]]) -> None:
    for cod, r in resultados.items():
        valor = r.get("resultado")
        num = r.get("numerador", 0)
        den = r.get("denominador", 0)
        if den > 0 and num > den:
            raise ValueError(
                f"KPI {cod}: numerador ({num}) maior que denominador ({den})."
            )
        if isinstance(valor, float) and isnan(valor):
            continue
        if r.get("unidade") == "%":
            if not (-1e-6 <= valor <= 100 + 1e-6):
                raise ValueError(
                    f"KPI {cod} percentual fora do intervalo [0,100]: {valor}"
                )
        if cod == "IGQ5":
            if not (0 - 1e-6 <= valor <= 5 + 1e-6):
                raise ValueError(f"IGQ5 fora do intervalo [0,5]: {valor}")
