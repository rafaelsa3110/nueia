"""Testes de normalização, aliases e transformação."""

from __future__ import annotations

import pandas as pd
import pytest

from src.transformacao import (
    normalizar_complexidade_prompt,
    normalizar_eficiencia,
    normalizar_escala_qualidade,
    normalizar_qualidade_prompt,
    normalizar_tempo_resposta,
    preparar_dataframe_curado,
)
from src.utilitarios import (
    normalizar_texto,
    para_snake_case,
    is_desconhecido,
    mapear_escala,
)
from src.extracao import canonicalizar_colunas, resolver_aliases
from config.config_coparito import COLUMN_ALIASES, QUALITY_SCALE_MAP


def test_normalizar_texto_remove_acentos_e_espacos():
    assert normalizar_texto("  Correção  Normativa  ") == "correcao normativa"
    assert normalizar_texto("Não\nse\taplica") == "nao se aplica"


def test_para_snake_case():
    assert para_snake_case("Tema Principal") == "tema_principal"
    assert para_snake_case("Correção Normativa") == "correcao_normativa"
    assert para_snake_case("") == "coluna_sem_nome"


def test_canonicalizar_colunas_evita_duplicidade():
    df = pd.DataFrame(columns=["Tema", "tema", "Outra"])
    df_new, mapping = canonicalizar_colunas(df)
    assert len(set(df_new.columns)) == 3
    assert "tema" in df_new.columns


def test_resolver_aliases_por_snake_case():
    df = pd.DataFrame(columns=["correcao_normativa", "completude", "tema_principal"])
    aliases_res = resolver_aliases(df, COLUMN_ALIASES)
    assert aliases_res["correcao_normativa"] == "correcao_normativa"
    assert aliases_res["completude"] == "completude"
    assert aliases_res["tema_principal"] == "tema_principal"


def test_normalizar_escala_qualidade_valores_validos():
    assert normalizar_escala_qualidade("5 - Impecável") == 5
    assert normalizar_escala_qualidade("1 - Inadequada") == 1
    assert normalizar_escala_qualidade("3") == 3


def test_normalizar_escala_qualidade_na():
    import math

    for v in ("N/A", "Não se aplica", "", None):
        assert math.isnan(normalizar_escala_qualidade(v))


def test_texto_desconhecido_registrado_como_nan():
    resultado = mapear_escala("valor_estranho_qualquer", QUALITY_SCALE_MAP)
    assert is_desconhecido(resultado)


def test_normalizar_qualidade_prompt():
    assert normalizar_qualidade_prompt("1 - Bem formulado") == 1
    assert normalizar_qualidade_prompt("0 - Mal formulado") == 0


def test_normalizar_complexidade_prompt():
    assert normalizar_complexidade_prompt("3 - Alta") == 3
    assert normalizar_complexidade_prompt("1 - Baixa") == 1


def test_normalizar_tempo_resposta():
    assert normalizar_tempo_resposta("3 - Rápido") == 3
    assert normalizar_tempo_resposta("1 - Lento") == 1


def test_normalizar_eficiencia():
    assert normalizar_eficiencia("0 - Resposta obtida na primeira tentativa") == 0
    assert normalizar_eficiencia("3 - Três ou mais interações/iterações") == 3


def test_preparar_dataframe_curado_preserva_original_e_calcula_derivadas():
    df = pd.DataFrame(
        {
            "correcao_normativa": ["5 - Impecável", "1 - Inadequada"],
            "completude": ["4 - Boa (melhorias pequenas)", "3 - Aceitável com ajustes"],
            "clareza_concisao": ["5 - Impecável", "3 - Aceitável com ajustes"],
            "encaminhamento": ["5 - Impecável", "N/A"],
            "fontes_evidencias": ["5 - Impecável", "N/A"],
            "seguranca_privacidade": ["5 - Impecável", "5 - Impecável"],
            "qualidade_prompt": ["1 - Bem formulado", "0 - Mal formulado"],
            "tema_principal": ["A", "B"],
        }
    )
    aliases_res = {c: c for c in df.columns}
    for extra in ("id_avaliacao", "avaliador", "pergunta", "comentarios",
                  "necessita_melhoria", "complexidade_prompt", "tempo_resposta",
                  "eficiencia_conversacional"):
        aliases_res[extra] = None
    curado, inc = preparar_dataframe_curado(df, aliases_res)
    assert "correcao_normativa_original" in curado.columns
    assert curado.loc[0, "correcao_normativa"] == 5
    assert curado.loc[1, "correcao_normativa"] == 1
    # IGQ5 esperado = 0.3*5 + 0.2*5 + 0.15*5 + 0.15*4 + 0.1*5 + 0.1*5 = 4.85
    assert curado.loc[0, "igq5_resposta"] == pytest.approx(4.85)
    assert curado.loc[1, "falha_critica"] is True or curado.loc[1, "falha_critica"] == True  # noqa: E712
    assert curado.loc[0, "gera_backlog"] is False or curado.loc[0, "gera_backlog"] == False  # noqa: E712
    # inconsistencias vazio (nenhum texto desconhecido)
    assert isinstance(inc, list)
