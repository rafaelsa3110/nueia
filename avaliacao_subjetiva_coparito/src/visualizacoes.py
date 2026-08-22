"""Fábrica de visualizações Plotly reutilizáveis no notebook e no Streamlit.

Todas as funções retornam objetos Plotly (`Figure`) e não chamam Streamlit.
"""

from __future__ import annotations

from typing import Any, Mapping

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


PALETA_STATUS = {
    "atingiu": "#1f7a3d",   # verde
    "nao_atingiu": "#b3261e",  # vermelho
    "neutro": "#3f51b5",   # azul
}


def _status_cor(atingiu: bool) -> str:
    return PALETA_STATUS["atingiu"] if atingiu else PALETA_STATUS["nao_atingiu"]


def criar_grafico_qualidade(resultados: Mapping[str, dict]) -> go.Figure:
    """Barras horizontais para TCN, TCE, TCC, TEA, TER, TSP."""
    codigos = ["TCN", "TCE", "TCC", "TEA", "TER", "TSP"]
    filtrado = {c: resultados[c] for c in codigos if c in resultados}
    df = pd.DataFrame(
        [
            {
                "kpi": r["codigo"],
                "resultado": r["resultado"] if r["resultado"] == r["resultado"] else 0,
                "meta": r["meta"],
                "atingiu": bool(r["atingiu_meta"]),
                "status": "Atingiu" if r["atingiu_meta"] else "Não atingiu",
                "numerador": r["numerador"],
                "denominador": r["denominador"],
            }
            for r in filtrado.values()
        ]
    )
    if df.empty:
        return go.Figure()
    df["cor"] = df["atingiu"].map(lambda x: _status_cor(bool(x)))
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=df["resultado"],
            y=df["kpi"],
            orientation="h",
            marker_color=df["cor"],
            text=df.apply(
                lambda r: f"{r['resultado']:.1f}% (meta {r['meta']:.0f}%)",
                axis=1,
            ),
            textposition="outside",
            hovertemplate=(
                "<b>%{y}</b><br>Resultado: %{x:.2f}%<br>"
                "Numerador: %{customdata[0]}<br>Denominador: %{customdata[1]}"
                "<extra></extra>"
            ),
            customdata=df[["numerador", "denominador"]].to_numpy(),
        )
    )
    for _, row in df.iterrows():
        fig.add_shape(
            type="line",
            x0=row["meta"], x1=row["meta"],
            y0=row["kpi"], y1=row["kpi"],
            line=dict(color="black", width=2, dash="dot"),
        )
    fig.update_layout(
        title="Qualidade e conformidade (TCN, TCE, TCC, TEA, TER, TSP)",
        xaxis_title="%",
        yaxis_title="",
        showlegend=False,
        xaxis=dict(range=[0, 105]),
        height=400,
    )
    return fig


def criar_heatmap_tema(df: pd.DataFrame, min_group_size: int = 5) -> go.Figure:
    """Heatmap: média da nota por critério qualitativo em cada tema."""
    from config.config_coparito import QUALITATIVE_CRITERIA

    if "tema_principal" not in df.columns or df.empty:
        return go.Figure()
    presentes = [c for c in QUALITATIVE_CRITERIA if c in df.columns]
    if not presentes:
        return go.Figure()
    tab = (
        df.groupby("tema_principal")[presentes]
        .mean(numeric_only=True)
        .round(2)
    )
    contagem = df.groupby("tema_principal").size()
    tab = tab.loc[contagem[contagem >= min_group_size].index]
    if tab.empty:
        fig = go.Figure()
        fig.update_layout(title=f"Sem tema com pelo menos {min_group_size} registros")
        return fig
    fig = px.imshow(
        tab,
        text_auto=".2f",
        color_continuous_scale="RdYlGn",
        zmin=1, zmax=5,
        aspect="auto",
        labels=dict(color="Nota média"),
    )
    fig.update_layout(title="Nota média por tema x critério", height=500)
    return fig


def criar_heatmap_igq5_tema(df: pd.DataFrame, min_group_size: int = 5) -> go.Figure:
    """Heatmap de uma coluna: IGQ5 médio (média ponderada) por tema.

    Usa a coluna já derivada `igq5_resposta` (calculada linha a linha com pesos
    renormalizados quando há critério N/A) e agrega por tema com média
    aritmética das IGQ5 individuais.
    """
    if (
        "tema_principal" not in df.columns
        or "igq5_resposta" not in df.columns
        or df.empty
    ):
        return go.Figure()
    contagem = df.groupby("tema_principal").size()
    temas_validos = contagem[contagem >= min_group_size].index
    if len(temas_validos) == 0:
        fig = go.Figure()
        fig.update_layout(title=f"Sem tema com pelo menos {min_group_size} registros")
        return fig
    tab = (
        df[df["tema_principal"].isin(temas_validos)]
        .groupby("tema_principal")["igq5_resposta"]
        .mean()
        .round(2)
        .to_frame(name="IGQ5")
        .sort_values("IGQ5", ascending=False)
    )
    fig = px.imshow(
        tab,
        text_auto=".2f",
        color_continuous_scale="RdYlGn",
        zmin=0, zmax=5,
        aspect="auto",
        labels=dict(color="IGQ5 médio"),
    )
    fig.update_layout(
        title="IGQ5 médio por tema (média ponderada dos 6 critérios)",
        height=max(300, 30 * len(tab)),
    )
    return fig


def criar_grafico_falhas(df: pd.DataFrame) -> go.Figure:
    """Barras da distribuição de motivos de falha crítica."""
    if "motivos_falha_critica" not in df.columns or df.empty:
        return go.Figure()
    from collections import Counter

    counter: Counter = Counter()
    for lst in df["motivos_falha_critica"]:
        # Aceita list, tuple, numpy.ndarray etc. (após ida-e-volta ao Parquet,
        # a coluna volta como ndarray, então `isinstance(lst, list)` falharia).
        if lst is None or isinstance(lst, str):
            continue
        try:
            counter.update(lst)
        except TypeError:
            continue
    if not counter:
        fig = go.Figure()
        fig.update_layout(title="Nenhuma falha crítica registrada")
        return fig
    itens = sorted(counter.items(), key=lambda x: x[1], reverse=True)
    labels, valores = zip(*itens)
    fig = go.Figure(
        go.Bar(x=list(labels), y=list(valores), marker_color=PALETA_STATUS["nao_atingiu"])
    )
    fig.update_layout(
        title="Falhas críticas por critério",
        yaxis_title="Ocorrências",
        height=400,
    )
    return fig


def criar_grafico_backlog(df: pd.DataFrame) -> go.Figure:
    """Barras: quantidade de itens de backlog por tema."""
    if "gera_backlog" not in df.columns or "tema_principal" not in df.columns:
        return go.Figure()
    dados = (
        df[df["gera_backlog"].fillna(False).astype(bool)]
        .groupby("tema_principal")
        .size()
        .sort_values(ascending=True)
    )
    if dados.empty:
        fig = go.Figure()
        fig.update_layout(title="Sem respostas a melhorar na seleção atual")
        return fig
    fig = go.Figure(
        go.Bar(
            x=dados.values,
            y=dados.index,
            orientation="h",
            marker_color=PALETA_STATUS["neutro"],
        )
    )
    fig.update_layout(
        title="Respostas a melhorar por tema",
        xaxis_title="Quantidade de respostas",
        height=max(300, 25 * len(dados)),
    )
    return fig


def criar_distribuicao_notas(df: pd.DataFrame) -> go.Figure:
    """Barras empilhadas de distribuição das notas 1..5 por critério."""
    from config.config_coparito import QUALITATIVE_CRITERIA

    presentes = [c for c in QUALITATIVE_CRITERIA if c in df.columns]
    if not presentes or df.empty:
        return go.Figure()
    distr = []
    for c in presentes:
        vc = df[c].dropna().value_counts().sort_index()
        for nota, qtd in vc.items():
            distr.append({"criterio": c, "nota": int(nota), "quantidade": int(qtd)})
    if not distr:
        return go.Figure()
    df_dist = pd.DataFrame(distr)
    fig = px.bar(
        df_dist,
        x="criterio",
        y="quantidade",
        color="nota",
        barmode="stack",
        color_continuous_scale="RdYlGn",
    )
    fig.update_layout(title="Distribuição de notas por critério", height=400)
    return fig
