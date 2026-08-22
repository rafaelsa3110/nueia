"""Aplicação de filtros interativos sobre o DataFrame curado."""

from __future__ import annotations

from typing import Any, Mapping

import pandas as pd


def aplicar_filtros(df: pd.DataFrame, filtros: Mapping[str, Any]) -> pd.DataFrame:
    """Aplica um dicionário de filtros e retorna o DataFrame filtrado.

    Filtros suportados (chaves opcionais):
      - "tema_principal": lista de temas
      - "complexidade_prompt": lista de valores (1,2,3)
      - "qualidade_prompt": lista (0,1)
      - "faixa_qualidade": (min,max) sobre igq5_resposta
      - "somente_falhas_criticas": bool
      - "somente_backlog": bool
      - "somente_aceitaveis": bool
      - "somente_nao_aceitaveis": bool
      - "avaliadores": lista de avaliadores (rastreabilidade)
    """
    if df is None or df.empty:
        return df

    resultado = df.copy()

    temas = filtros.get("tema_principal")
    if temas and "tema_principal" in resultado.columns:
        resultado = resultado[resultado["tema_principal"].isin(list(temas))]

    complex_vals = filtros.get("complexidade_prompt")
    if complex_vals and "complexidade_prompt" in resultado.columns:
        resultado = resultado[resultado["complexidade_prompt"].isin(list(complex_vals))]

    qual_vals = filtros.get("qualidade_prompt")
    if qual_vals is not None and len(qual_vals) > 0 and "qualidade_prompt" in resultado.columns:
        resultado = resultado[resultado["qualidade_prompt"].isin(list(qual_vals))]

    faixa = filtros.get("faixa_qualidade")
    if faixa and "igq5_resposta" in resultado.columns:
        low, high = float(faixa[0]), float(faixa[1])
        mask = resultado["igq5_resposta"].between(low, high, inclusive="both")
        # Não descarta linhas com IGQ5 NaN silenciosamente: só filtra as com valor
        mask = mask | resultado["igq5_resposta"].isna()
        # Se o usuário definiu faixa, ele quer filtrar quem tem valor no intervalo
        if faixa != (0.0, 5.0):
            mask = resultado["igq5_resposta"].between(low, high, inclusive="both")
        resultado = resultado[mask]

    if filtros.get("somente_falhas_criticas") and "falha_critica" in resultado.columns:
        resultado = resultado[resultado["falha_critica"].fillna(False).astype(bool)]

    if filtros.get("somente_backlog") and "gera_backlog" in resultado.columns:
        resultado = resultado[resultado["gera_backlog"].fillna(False).astype(bool)]

    if filtros.get("somente_aceitaveis") and "resposta_aceitavel" in resultado.columns:
        resultado = resultado[resultado["resposta_aceitavel"].fillna(False).astype(bool)]

    if filtros.get("somente_nao_aceitaveis") and "resposta_aceitavel" in resultado.columns:
        resultado = resultado[~resultado["resposta_aceitavel"].fillna(False).astype(bool)]

    avaliadores = filtros.get("avaliadores")
    if avaliadores and "avaliador" in resultado.columns:
        resultado = resultado[resultado["avaliador"].isin(list(avaliadores))]

    return resultado


def descrever_filtros(filtros: Mapping[str, Any]) -> list[str]:
    """Produz lista legível dos filtros ativos para exibição no painel."""
    ativos: list[str] = []
    for chave, valor in filtros.items():
        if valor is None:
            continue
        if isinstance(valor, (list, tuple, set)) and len(valor) == 0:
            continue
        if isinstance(valor, bool) and not valor:
            continue
        ativos.append(f"{chave} = {valor}")
    return ativos
