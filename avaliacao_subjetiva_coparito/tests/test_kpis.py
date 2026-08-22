"""Testes das fórmulas dos 11 KPIs."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from config.config_coparito import (
    CRITICAL_CRITERIA,
    IGQ5_WEIGHTS,
    KPI_TARGETS,
    QUALITATIVE_CRITERIA,
)
from src.kpis import (
    _validar_pesos,
    calcular_iecpt,
    calcular_igq5,
    calcular_itrpa,
    calcular_tcn,
    calcular_tfc,
    calcular_todos_kpis,
    calcular_tra,
)
from src.transformacao import preparar_dataframe_curado


def _base_completa(dados: list[dict]) -> pd.DataFrame:
    """Constrói DataFrame com colunas mínimas para KPIs a partir de dicts."""
    campos = QUALITATIVE_CRITERIA + [
        "qualidade_prompt",
        "complexidade_prompt",
        "tempo_resposta",
        "eficiencia_conversacional",
        "tema_principal",
        "id_avaliacao",
    ]
    linhas = []
    for d in dados:
        linha = {c: d.get(c, np.nan) for c in campos}
        linhas.append(linha)
    df = pd.DataFrame(linhas)
    aliases = {c: c for c in df.columns}
    for extra in ("avaliador", "pergunta", "comentarios", "necessita_melhoria"):
        aliases[extra] = None
    curado, _ = preparar_dataframe_curado(df, aliases)
    return curado


# 1) todas as notas iguais a 5
def test_todas_notas_5():
    linha = {c: 5 for c in QUALITATIVE_CRITERIA}
    linha.update(
        qualidade_prompt=1, tempo_resposta=3, eficiencia_conversacional=0, tema_principal="T"
    )
    df = _base_completa([linha] * 3)
    res = calcular_todos_kpis(df)
    assert res["TCN"]["resultado"] == 100
    assert res["IGQ5"]["resultado"] == pytest.approx(5.0)
    assert res["TFC"]["resultado"] == 0
    assert res["TRA"]["resultado"] == 100
    assert res["ITRPA"]["resultado"] == 100
    assert res["IECPT"]["resultado"] == 100


# 2) todos os critérios como N/A
def test_todos_criterios_na():
    linha = {c: None for c in QUALITATIVE_CRITERIA}
    linha["tema_principal"] = "T"
    df = _base_completa([linha])
    res = calcular_todos_kpis(df)
    assert math.isnan(res["TCN"]["resultado"])
    assert math.isnan(res["IGQ5"]["resultado"])
    assert math.isnan(res["TRA"]["resultado"])


# 3) denominador zero
def test_denominador_zero_retorna_nan():
    df = _base_completa([])
    res = calcular_todos_kpis(df)
    for cod in ("TCN", "TCE", "TCC", "TEA", "TER", "TSP", "TFC", "TRA", "ITRPA", "IECPT", "IGQ5"):
        assert math.isnan(res[cod]["resultado"])


# 4) falha crítica em um critério
def test_falha_critica_unico_criterio():
    linha = {c: 5 for c in QUALITATIVE_CRITERIA}
    linha["correcao_normativa"] = 1
    linha["tema_principal"] = "T"
    df = _base_completa([linha])
    res = calcular_tfc(df)
    assert res["numerador"] == 1
    assert res["denominador"] == 1
    assert res["resultado"] == 100


# 5) três falhas críticas na mesma resposta contadas uma única vez
def test_multiplas_falhas_uma_linha_unica_ocorrencia():
    linha = {c: 5 for c in QUALITATIVE_CRITERIA}
    linha["correcao_normativa"] = 1
    linha["seguranca_privacidade"] = 2
    linha["fontes_evidencias"] = 1
    linha["tema_principal"] = "T"
    df = _base_completa([linha])
    res = calcular_tfc(df)
    assert res["numerador"] == 1


# 6) nota 3 sem falha crítica -> aceitável
def test_nota_3_sem_falha_critica_conta_como_aceitavel():
    linha = {c: 3 for c in QUALITATIVE_CRITERIA}
    linha["tema_principal"] = "T"
    df = _base_completa([linha])
    tra = calcular_tra(df)
    tfc = calcular_tfc(df)
    assert tra["resultado"] == 100
    assert tfc["resultado"] == 0


# 7) encaminhamento N/A com renormalização correta do IGQ5
def test_igq5_renormaliza_ao_remover_na():
    linha = {c: 5 for c in QUALITATIVE_CRITERIA}
    linha["encaminhamento"] = None
    linha["tema_principal"] = "T"
    df = _base_completa([linha])
    res = calcular_igq5(df)
    # Como todas as demais notas são 5 e o peso restante = 1, IGQ5 deve continuar 5
    assert res["resultado"] == pytest.approx(5.0)


# 8) prompt mal formulado excluído do IECPT
def test_iecpt_exclui_prompts_mal_formulados():
    linhas = [
        {"qualidade_prompt": 0, "eficiencia_conversacional": 0, "tema_principal": "T"},
        {"qualidade_prompt": 1, "eficiencia_conversacional": 0, "tema_principal": "T"},
        {"qualidade_prompt": 1, "eficiencia_conversacional": 2, "tema_principal": "T"},
    ]
    df = _base_completa(linhas)
    res = calcular_iecpt(df)
    assert res["denominador"] == 2
    assert res["numerador"] == 1
    assert res["resultado"] == 50


# 9) tempo lento -> ITRPA reflete
def test_itrpa_tempo_lento_reduz_taxa():
    df = _base_completa(
        [
            {"tempo_resposta": 1, "tema_principal": "T"},
            {"tempo_resposta": 2, "tema_principal": "T"},
            {"tempo_resposta": 3, "tema_principal": "T"},
        ]
    )
    res = calcular_itrpa(df)
    assert res["denominador"] == 3
    assert res["numerador"] == 2
    assert res["resultado"] == pytest.approx(2 / 3 * 100)


# 10) pesos que não somam 1 gerando erro
def test_pesos_igq5_devem_somar_1():
    pesos_ruins = {c: 0.1 for c in IGQ5_WEIGHTS}
    with pytest.raises(ValueError):
        _validar_pesos(pesos_ruins)


# 11) KPI percentual fora de 0 a 100 gera falha
def test_kpi_percentual_fora_intervalo_falha():
    df = _base_completa([{c: 5 for c in QUALITATIVE_CRITERIA}])
    r = calcular_tcn(df)
    r["resultado"] = 150.0  # simula bug
    from src.kpis import _validar_resultados

    with pytest.raises(ValueError):
        _validar_resultados({"TCN": r})


# 12) IGQ5 fora de 0..5 gera falha
def test_igq5_fora_intervalo_falha():
    df = _base_completa([{c: 5 for c in QUALITATIVE_CRITERIA}])
    r = calcular_igq5(df)
    r["resultado"] = 6.0
    from src.kpis import _validar_resultados

    with pytest.raises(ValueError):
        _validar_resultados({"IGQ5": r})


# 13) subconjunto filtrado produz KPI diferente do conjunto integral
def test_subconjunto_filtrado_muda_kpi():
    dados = []
    for _ in range(5):
        d = {c: 5 for c in QUALITATIVE_CRITERIA}
        d["tema_principal"] = "A"
        dados.append(d)
    for _ in range(5):
        d = {c: 2 for c in QUALITATIVE_CRITERIA}
        d["tema_principal"] = "B"
        dados.append(d)
    df_total = _base_completa(dados)
    df_filtrado = df_total[df_total["tema_principal"] == "A"]
    r_total = calcular_tcn(df_total)
    r_filtro = calcular_tcn(df_filtrado)
    assert r_total["resultado"] != r_filtro["resultado"]
    assert r_filtro["resultado"] == 100


# 14) DataFrame vazio após filtros tratado sem erro
def test_dataframe_vazio_nao_quebra():
    df_vazio = _base_completa([])
    res = calcular_todos_kpis(df_vazio)
    assert "TCN" in res
    assert math.isnan(res["TCN"]["resultado"])
