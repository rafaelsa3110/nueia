"""Painel Streamlit — Monitoramento dos KPIs do AV Coparito (Opção B).

Recarga: os KPIs são SEMPRE recalculados sobre `df_filtrado` após a aplicação
dos filtros. Este arquivo apenas orquestra UI; fórmulas ficam em `src/kpis.py`.

Execução local:

    streamlit run streamlit_app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Garante que `config/` e `src/` sejam importáveis quando o Streamlit é
# executado a partir da raiz do projeto.
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from config.config_coparito import (  # noqa: E402
    CONFIG,
    CRITICAL_CRITERIA,
    CURATED_PARQUET_PATH,
    IGQ5_WEIGHTS,
    KPI_DEFINITIONS,
    KPI_TARGETS,
    PHASE_TARGETS,
    QUALITATIVE_CRITERIA,
    get_active_targets,
    resolver_ambiente,
)
from src.filtros import aplicar_filtros, descrever_filtros  # noqa: E402
from src.kpis import calcular_todos_kpis  # noqa: E402
from src.visualizacoes import (  # noqa: E402
    criar_distribuicao_notas,
    criar_grafico_backlog,
    criar_grafico_falhas,
    criar_grafico_qualidade,
    criar_heatmap_igq5_tema,
    criar_heatmap_tema,
)


st.set_page_config(
    page_title="Painel de KPIs do AV Coparito",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Carregamento da base curada
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Carregando base curada...")
def carregar_base_curada() -> tuple[pd.DataFrame, str]:
    """Carrega o Parquet curado do caminho resolvido pelo ambiente.

    - Em Fabric, `CURATED_PARQUET_PATH` aponta para `/lakehouse/default/Files/...`.
    - Em VS Code / local, aponta para `<projeto>/avaliacao_subjetiva/curated/...`.
    - Um segundo candidato (`data/curated/...`) é aceito como fallback histórico.
    """
    candidatos = [
        CURATED_PARQUET_PATH,
        Path(CONFIG["curated_parquet"]),
        Path(CONFIG["local_curated_parquet"]),
    ]
    ultimo_erro: str = ""
    vistos: set[str] = set()
    for caminho in candidatos:
        chave = str(caminho)
        if chave in vistos:
            continue
        vistos.add(chave)
        if caminho.exists():
            try:
                df = pd.read_parquet(caminho)
                return df, chave
            except Exception as exc:
                ultimo_erro = f"Falha ao ler {caminho}: {exc}"
                continue
    raise FileNotFoundError(
        "Base curada Parquet não encontrada. Execute o notebook para gerá-la. "
        f"Caminhos tentados: {[str(c) for c in candidatos]}. Erro: {ultimo_erro}"
    )


# ---------------------------------------------------------------------------
# Sidebar — filtros
# ---------------------------------------------------------------------------
ROTULOS_FASE: dict[str, str] = {
    "piloto_controlado": "1 - Piloto controlado",
    "publico_interno_ampliado": "2 - Público interno ampliado",
    "consolidacao_operacional": "3 - Consolidação operacional",
}

ROTULOS_COMPLEXIDADE: dict[float, str] = {
    1.0: "1 - baixa",
    2.0: "2 - média",
    3.0: "3 - alta",
}

ROTULOS_QUALIDADE_PROMPT: dict[float, str] = {
    0.0: "0 - mal formulado",
    1.0: "1 - bem formulado",
}


def _sidebar_filtros(df: pd.DataFrame) -> dict:
    st.sidebar.header("Filtros")

    fase = st.sidebar.selectbox(
        "Fase de implantação",
        options=list(PHASE_TARGETS.keys()),
        index=list(PHASE_TARGETS.keys()).index(CONFIG["current_phase"]),
        format_func=lambda k: ROTULOS_FASE.get(k, k),
    )

    temas_disp = sorted(
        [t for t in df.get("tema_principal", pd.Series(dtype=object)).dropna().unique()]
    )
    temas_sel = st.sidebar.multiselect("Tema principal", temas_disp)

    complex_disp = sorted(
        [c for c in df.get("complexidade_prompt", pd.Series(dtype=float)).dropna().unique()]
    )
    complex_sel = st.sidebar.multiselect(
        "Complexidade do prompt",
        complex_disp,
        format_func=lambda v: ROTULOS_COMPLEXIDADE.get(float(v), str(v)),
    )

    qual_disp = sorted(
        [c for c in df.get("qualidade_prompt", pd.Series(dtype=float)).dropna().unique()]
    )
    qual_sel = st.sidebar.multiselect(
        "Qualidade do prompt",
        qual_disp,
        format_func=lambda v: ROTULOS_QUALIDADE_PROMPT.get(float(v), str(v)),
    )

    faixa = st.sidebar.slider("Faixa IGQ5 por resposta", 0.0, 5.0, (0.0, 5.0), step=0.1)

    st.sidebar.markdown("---")
    somente_fc = st.sidebar.checkbox("Somente falhas críticas", value=False)
    somente_bk = st.sidebar.checkbox("Somente respostas a melhorar", value=False)
    somente_ac = st.sidebar.checkbox("Somente respostas aceitáveis", value=False)
    somente_nac = st.sidebar.checkbox("Somente respostas não aceitáveis", value=False)

    st.sidebar.markdown("---")
    st.sidebar.caption(
        "Avaliadores são exibidos apenas como filtro de rastreabilidade. "
        "Não há ranking nem comparação individual."
    )
    avaliadores_disp = sorted(
        [
            str(a)
            for a in df.get("avaliador", pd.Series(dtype=object)).dropna().unique()
        ]
    )
    avaliadores_sel = st.sidebar.multiselect(
        "Avaliadores (rastreabilidade)", avaliadores_disp
    )

    st.sidebar.markdown("---")
    col_a, col_b = st.sidebar.columns(2)
    if col_a.button("Limpar filtros"):
        for k in list(st.session_state.keys()):
            if k.startswith("filtro_"):
                del st.session_state[k]
        st.rerun()
    if col_b.button("Seleção padrão"):
        st.info("A seleção padrão exibe toda a base curada.")

    return {
        "fase": fase,
        "tema_principal": temas_sel,
        "complexidade_prompt": complex_sel,
        "qualidade_prompt": qual_sel,
        "faixa_qualidade": faixa,
        "somente_falhas_criticas": somente_fc,
        "somente_backlog": somente_bk,
        "somente_aceitaveis": somente_ac,
        "somente_nao_aceitaveis": somente_nac,
        "avaliadores": avaliadores_sel,
    }


# ---------------------------------------------------------------------------
# Componentes de UI
# ---------------------------------------------------------------------------
def _cartao_kpi(r: dict) -> None:
    delta = r.get("diferenca_para_meta")
    valor = r.get("resultado")
    if isinstance(valor, float) and np.isnan(valor):
        texto_valor = "s/ dados"
    else:
        texto_valor = f"{valor:.2f}{r['unidade']}"
    delta_txt = None
    if isinstance(delta, float) and not np.isnan(delta):
        delta_txt = f"{delta:+.2f}"
    # TFC: menor é melhor -> delta invertido
    inverse = r["direcao_meta"] == "menor_ou_igual"
    st.metric(
        label=f"{r['codigo']} — {r['nome']}",
        value=texto_valor,
        delta=delta_txt,
        delta_color="inverse" if inverse else "normal",
        help=(
            f"{KPI_DEFINITIONS.get(r['codigo'], '')}\n\n"
            f"Meta: {r['meta']}{r['unidade']} | "
            f"Numerador: {r['numerador']} | Denominador: {r['denominador']} | "
            f"Excluídos: {r['excluidos']}"
        ),
    )


def _tabela_kpis(resultados: dict):
    ids_kpi: dict[str, int] = {
        "TCN": 1, "TCE": 2, "TCC": 3, "TEA": 4, "TER": 5, "TSP": 6,
        "IGQ5": 7, "TFC": 8, "TRA": 9, "ITRPA": 10, "IECPT": 11,
    }
    linhas = []
    for r in resultados.values():
        linhas.append(
            {
                "ID": ids_kpi.get(r["codigo"]),
                "KPI": r["codigo"],
                "Nome": r["nome"],
                "Resultado": r["resultado"],
                "Meta": r["meta"],
                "Δ Meta": r["diferenca_para_meta"],
                "Numerador": r["numerador"],
                "Denominador": r["denominador"],
                "Excluídos (N/A)": r["excluidos"],
                "Atingiu": "✅" if r["atingiu_meta"] else "❌",
            }
        )
    df = pd.DataFrame(linhas)
    return df.style.hide(axis="index").format(
        {"Resultado": "{:.1f}", "Meta": "{:.1f}", "Δ Meta": "{:+.1f}"},
        na_rep="—",
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    st.title("📊 Painel de KPIs do AV Coparito")
    st.caption(
        f"Projeto: {CONFIG['project_name']} · "
        f"Regras v{CONFIG['kpi_ruleset_version']} · "
        f"Modelo: {CONFIG.get('llm_model', 'não informado')} · "
        f"Fase atual: "
        f"{ROTULOS_FASE.get(CONFIG['current_phase'], CONFIG['current_phase'])}"
    )

    try:
        df_curado, caminho = carregar_base_curada()
    except FileNotFoundError as exc:
        st.error(str(exc))
        st.stop()
        return

    filtros = _sidebar_filtros(df_curado)
    metas_ativas = get_active_targets(filtros["fase"])

    df_filtrado = aplicar_filtros(df_curado, filtros)

    st.write(
        f"**Registros:** {len(df_curado)} totais · "
        f"**{len(df_filtrado)} após filtros**"
    )
    ativos = descrever_filtros(filtros)
    if ativos:
        with st.expander("Filtros ativos"):
            for a in ativos:
                st.write(f"- {a}")

    if len(df_filtrado) == 0:
        st.warning("Nenhum registro satisfaz os filtros selecionados.")
        return
    if len(df_filtrado) < CONFIG["min_group_size"]:
        st.warning(
            f"Amostra filtrada muito pequena ({len(df_filtrado)} registros). "
            f"Recomenda-se pelo menos {CONFIG['min_group_size']}."
        )

    # RECÁLCULO DINÂMICO (Opção B)
    resultados = calcular_todos_kpis(
        df_filtrado,
        weights=IGQ5_WEIGHTS,
        targets=metas_ativas,
        critical_criteria=CRITICAL_CRITERIA,
    )

    aba_exec, aba_qual, aba_risco, aba_temas, aba_det, aba_dq = st.tabs(
        [
            "Visão executiva",
            "Qualidade e conformidade",
            "Riscos e melhorias",
            "Temas e complexidade",
            "Detalhamento",
            "Qualidade dos dados",
        ]
    )

    # --- Visão executiva ---
    with aba_exec:
        st.subheader("Indicadores principais da fase")
        c1, c2, c3 = st.columns(3)
        with c1:
            _cartao_kpi(resultados["TRA"])
        with c2:
            _cartao_kpi(resultados["ITRPA"])
        with c3:
            _cartao_kpi(resultados["IECPT"])
        c4, c5 = st.columns(2)
        with c4:
            _cartao_kpi(resultados["TFC"])
        with c5:
            _cartao_kpi(resultados["IGQ5"])

        st.markdown("---")
        st.subheader("Resumo da amostra filtrada")
        colu = st.columns(4)
        colu[0].metric("Registros filtrados", len(df_filtrado))
        colu[1].metric(
            "Falhas críticas",
            int(df_filtrado.get("falha_critica", pd.Series(dtype=bool)).fillna(False).sum()),
        )
        colu[2].metric(
            "Respostas a melhorar",
            int(df_filtrado.get("gera_backlog", pd.Series(dtype=bool)).fillna(False).sum()),
        )
        colu[3].metric(
            "Temas cobertos",
            int(df_filtrado.get("tema_principal", pd.Series(dtype=object)).nunique()),
        )

        atendeu_todos = all(
            resultados[k]["atingiu_meta"] for k in ("TRA", "ITRPA", "IECPT")
        )
        if atendeu_todos:
            st.success("Todos os critérios mínimos da fase foram atingidos na amostra filtrada.")
        else:
            st.warning("Um ou mais critérios mínimos da fase não foram atingidos.")

        n_falhas_criticas = int(
            df_filtrado.get("falha_critica", pd.Series(dtype=bool)).fillna(False).sum()
        )
        if n_falhas_criticas > 0:
            plural = "s" if n_falhas_criticas > 1 else ""
            st.error(
                f"🚨 Atenção: {n_falhas_criticas} falha{plural} crítica{plural} "
                f"ainda não resolvida{plural} na amostra filtrada. "
                "A meta do KPI **TFC** (= 0%) não foi atingida — verifique a aba "
                "**Riscos e melhorias** para detalhes."
            )

    # --- Qualidade e conformidade ---
    with aba_qual:
        st.subheader("TCN, TCE, TCC, TEA, TER, TSP")
        st.plotly_chart(criar_grafico_qualidade(resultados), use_container_width=True)
        st.dataframe(_tabela_kpis({k: resultados[k] for k in ["TCN", "TCE", "TCC", "TEA", "TER", "TSP"]}))

    # --- Riscos e backlog ---
    with aba_risco:
        st.subheader("Falhas críticas e respostas a melhorar")
        c1, c2 = st.columns(2)
        with c1:
            _cartao_kpi(resultados["TFC"])
            st.plotly_chart(criar_grafico_falhas(df_filtrado), use_container_width=True)
        with c2:
            st.plotly_chart(criar_grafico_backlog(df_filtrado), use_container_width=True)
        st.markdown("### Distribuição de notas de 1 a 5 por critério")
        st.plotly_chart(criar_distribuicao_notas(df_filtrado), use_container_width=True)

        st.markdown("### Detalhes das falhas críticas na amostra")
        cols_visiveis = [
            c
            for c in (
                "id_avaliacao",
                "tema_principal",
                "pergunta",
                "motivos_falha_critica",
                "comentarios",
            )
            if c in df_filtrado.columns
        ]
        st.dataframe(
            df_filtrado[df_filtrado.get("falha_critica", False).fillna(False).astype(bool)][cols_visiveis]
        )

    # --- Temas e complexidade ---
    with aba_temas:
        st.subheader("Cobertura por tema e complexidade")
        min_group = CONFIG["min_group_size"]
        rec = CONFIG["recommended_questions_per_theme"]
        if "tema_principal" in df_filtrado.columns:
            por_tema = df_filtrado.groupby("tema_principal").size().reset_index(name="quantidade")
            fig = px.bar(por_tema.sort_values("quantidade"), x="quantidade", y="tema_principal", orientation="h")
            fig.update_layout(title="Testes por tema", height=max(300, 20 * len(por_tema)))
            st.plotly_chart(fig, use_container_width=True)

            baixa_cobertura = por_tema[por_tema["quantidade"] < rec]
            if not baixa_cobertura.empty:
                st.warning(
                    f"Temas com menos de {rec} perguntas: "
                    + ", ".join(baixa_cobertura["tema_principal"].astype(str).tolist())
                )

        if "complexidade_prompt" in df_filtrado.columns:
            por_complex = (
                df_filtrado["complexidade_prompt"].dropna().value_counts().sort_index()
            )
            por_complex.index = por_complex.index.map(
                lambda v: ROTULOS_COMPLEXIDADE.get(float(v), str(v))
            )
            por_complex.index.name = "Complexidade"
            st.write("**Distribuição por complexidade do prompt**")
            st.dataframe(por_complex.rename("quantidade"))

        st.plotly_chart(criar_heatmap_tema(df_filtrado, min_group), use_container_width=True)
        st.plotly_chart(criar_heatmap_igq5_tema(df_filtrado, min_group), use_container_width=True)

    # --- Detalhamento ---
    with aba_det:
        st.subheader("Detalhamento por resposta")
        cols_visiveis = [
            c
            for c in (
                "id_avaliacao",
                "tema_principal",
                "pergunta",
                "qualidade_prompt",
                "complexidade_prompt",
                *QUALITATIVE_CRITERIA,
                "igq5_resposta",
                "falha_critica",
                "motivos_falha_critica",
                "resposta_aceitavel",
                "gera_backlog",
                "criterios_backlog",
                "comentarios",
            )
            if c in df_filtrado.columns
        ]
        st.dataframe(df_filtrado[cols_visiveis])

        csv = df_filtrado[cols_visiveis].to_csv(index=False).encode("utf-8")
        st.download_button(
            "Exportar visão filtrada (CSV)",
            data=csv,
            file_name="visao_filtrada_coparito.csv",
            mime="text/csv",
        )
        try:
            import io

            buf = io.BytesIO()
            df_filtrado[cols_visiveis].to_parquet(buf, index=False)
            st.download_button(
                "Exportar visão filtrada (Parquet)",
                data=buf.getvalue(),
                file_name="visao_filtrada_coparito.parquet",
                mime="application/octet-stream",
            )
        except Exception:
            st.caption("Parquet indisponível (pyarrow ausente).")

    # --- Qualidade dos dados ---
    with aba_dq:
        st.subheader("Qualidade dos dados")

        with st.expander("ℹ️ Sobre os KPIs", expanded=False):
            st.markdown(
                "Definição de cada indicador calculado pelo painel:"
            )
            ids_kpi = {
                "TCN": 1, "TCE": 2, "TCC": 3, "TEA": 4, "TER": 5, "TSP": 6,
                "IGQ5": 7, "TFC": 8, "TRA": 9, "ITRPA": 10, "IECPT": 11,
            }
            for codigo, definicao in KPI_DEFINITIONS.items():
                nome = resultados[codigo]["nome"] if codigo in resultados else codigo
                st.markdown(
                    f"- **{ids_kpi.get(codigo, '?')}. {codigo} — {nome}**: {definicao}"
                )

        st.write("Resumo do carregamento atual")
        amb = resolver_ambiente()
        resumo = {
            "Total de registros carregados": len(df_curado),
            "Registros após filtros": len(df_filtrado),
            "Versão das regras": CONFIG["kpi_ruleset_version"],
            "Ambiente": amb["ambiente"],
            "Base path": amb["base_path"],
            "Origem": caminho,
        }
        st.json(resumo)

        st.markdown("### N/A por critério (amostra filtrada)")
        na_info = {}
        for c in QUALITATIVE_CRITERIA + [
            "qualidade_prompt",
            "complexidade_prompt",
            "tempo_resposta",
            "eficiencia_conversacional",
        ]:
            if c in df_filtrado.columns:
                na_info[c] = int(df_filtrado[c].isna().sum())
        st.dataframe(pd.DataFrame([na_info]).T.rename(columns={0: "Quantidade N/A"}))

        st.markdown("### Tabela completa de KPIs")
        st.dataframe(_tabela_kpis(resultados))


if __name__ == "__main__":
    main()
