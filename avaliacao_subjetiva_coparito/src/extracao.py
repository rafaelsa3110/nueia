"""Extração e descoberta de esquema do arquivo Excel de origem."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from src.utilitarios import normalizar_texto, para_snake_case


class FonteNaoEncontradaError(FileNotFoundError):
    """Levantada quando o arquivo Excel de origem não existe."""


class AbaNaoEncontradaError(ValueError):
    """Levantada quando a aba requerida não existe no arquivo."""


class CabecalhoNaoIdentificadoError(ValueError):
    """Levantada quando não é possível localizar a linha de cabeçalho."""


def validar_fonte(caminho: str | Path) -> Path:
    """Confirma existência do arquivo de origem."""
    p = Path(caminho)
    if not p.exists():
        raise FonteNaoEncontradaError(
            f"Arquivo de origem não encontrado: {caminho}"
        )
    return p


def listar_abas(caminho: str | Path) -> list[str]:
    """Lista as abas do arquivo Excel sem executar macros."""
    with pd.ExcelFile(caminho, engine="openpyxl") as xls:
        return list(xls.sheet_names)


def _linha_parece_cabecalho(valores: list[object], min_textos: int = 3) -> bool:
    """Heurística: linha com pelo menos `min_textos` valores textuais distintos
    é candidata a cabeçalho."""
    textos = [normalizar_texto(v) for v in valores if v is not None]
    textos = [t for t in textos if t and not t.replace(".", "").isdigit()]
    return len(set(textos)) >= min_textos


def identificar_linha_cabecalho(
    caminho: str | Path,
    aba: str,
    max_scan: int = 15,
) -> int:
    """Identifica a linha (0-index) do cabeçalho, tolerando linhas introdutórias."""
    df_amostra = pd.read_excel(
        caminho,
        sheet_name=aba,
        engine="openpyxl",
        header=None,
        nrows=max_scan,
    )
    for i in range(len(df_amostra)):
        linha = df_amostra.iloc[i].tolist()
        if _linha_parece_cabecalho(linha):
            return i
    raise CabecalhoNaoIdentificadoError(
        "Não foi possível identificar automaticamente a linha de cabeçalho. "
        "Ajuste `linha_cabecalho` manualmente."
    )


def ler_dados_brutos(
    caminho: str | Path,
    aba: str,
    linha_cabecalho: int | None = None,
) -> tuple[pd.DataFrame, int]:
    """Lê os dados brutos usando a linha de cabeçalho identificada."""
    validar_fonte(caminho)
    if aba not in listar_abas(caminho):
        raise AbaNaoEncontradaError(
            f"Aba '{aba}' não encontrada. Abas disponíveis: {listar_abas(caminho)}"
        )
    if linha_cabecalho is None:
        linha_cabecalho = identificar_linha_cabecalho(caminho, aba)
    df = pd.read_excel(
        caminho,
        sheet_name=aba,
        engine="openpyxl",
        header=linha_cabecalho,
    )
    return df, linha_cabecalho


def canonicalizar_colunas(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """Renomeia colunas para snake_case e retorna o mapeamento original->canônico."""
    mapeamento: dict[str, str] = {}
    novos_nomes: list[str] = []
    usados: dict[str, int] = {}
    for original in df.columns:
        canonico_base = para_snake_case(original)
        canonico = canonico_base
        if canonico in usados:
            usados[canonico] += 1
            canonico = f"{canonico_base}_{usados[canonico]}"
        else:
            usados[canonico] = 0
        mapeamento[str(original)] = canonico
        novos_nomes.append(canonico)
    df_renomeado = df.copy()
    df_renomeado.columns = novos_nomes
    return df_renomeado, mapeamento


def resolver_aliases(
    df: pd.DataFrame,
    aliases: Mapping[str, list[str]],
) -> dict[str, str | None]:
    """Resolve o nome canônico para cada campo lógico usando os aliases.

    Retorna dicionário {campo_logico: nome_da_coluna_no_df ou None}.
    """
    colunas_normalizadas = {para_snake_case(c): c for c in df.columns}
    # Fallback: também mapeia versão textual normalizada
    colunas_texto_norm = {normalizar_texto(c): c for c in df.columns}

    resolvido: dict[str, str | None] = {}
    for campo_logico, opcoes in aliases.items():
        encontrado: str | None = None
        for opcao in opcoes:
            chave = para_snake_case(opcao)
            if chave in colunas_normalizadas:
                encontrado = colunas_normalizadas[chave]
                break
            chave_txt = normalizar_texto(opcao)
            if chave_txt in colunas_texto_norm:
                encontrado = colunas_texto_norm[chave_txt]
                break
        resolvido[campo_logico] = encontrado
    return resolvido


def exigir_colunas(
    resolvido: Mapping[str, str | None],
    obrigatorias: list[str],
    df_columns: list[str],
    aliases: Mapping[str, list[str]],
) -> None:
    """Erro descritivo se coluna indispensável não foi encontrada."""
    faltando = [c for c in obrigatorias if not resolvido.get(c)]
    if faltando:
        detalhe = {c: aliases.get(c, []) for c in faltando}
        raise KeyError(
            "Colunas essenciais não localizadas na planilha. "
            f"Faltando: {faltando}. Aliases tentados: {detalhe}. "
            f"Colunas disponíveis: {df_columns}"
        )


def executar_extracao(
    caminho: str | Path,
    aba: str,
    aliases: Mapping[str, list[str]],
    obrigatorias: list[str] | None = None,
    linha_cabecalho: int | None = None,
) -> dict[str, Any]:
    """Pipeline de extração completo.

    Retorna dicionário com df bruto, df canônico, mapeamento e aliases resolvidos.
    """
    df_bruto, header_row = ler_dados_brutos(caminho, aba, linha_cabecalho)
    df_canonico, mapeamento = canonicalizar_colunas(df_bruto)
    resolvido = resolver_aliases(df_canonico, aliases)
    if obrigatorias:
        exigir_colunas(resolvido, obrigatorias, list(df_canonico.columns), aliases)
    return {
        "df_bruto": df_bruto,
        "df_canonico": df_canonico,
        "mapeamento_colunas": mapeamento,
        "aliases_resolvidos": resolvido,
        "linha_cabecalho": header_row,
    }


def ler_perguntas_por_id(
    caminho: str | Path,
    aba: str = "Prompt_Gabarito_Resposta",
    coluna_id: str = "ID",
    coluna_pergunta: str = "Prompt",
    linha_cabecalho: int | None = None,
) -> pd.DataFrame:
    """Lê a aba de gabaritos e retorna DataFrame `[id_avaliacao, pergunta]`.

    - `id_avaliacao` corresponde à coluna `coluna_id` da aba.
    - `pergunta` corresponde à coluna `coluna_pergunta`.
    - Levanta `AbaNaoEncontradaError` se a aba não existir.
    - Levanta `KeyError` se as colunas de identificação/pergunta não forem localizadas
      após a canonicalização.
    """
    validar_fonte(caminho)
    if aba not in listar_abas(caminho):
        raise AbaNaoEncontradaError(
            f"Aba de gabaritos '{aba}' não encontrada no arquivo."
        )
    df_bruto, _ = ler_dados_brutos(caminho, aba, linha_cabecalho)
    df_canonico, _ = canonicalizar_colunas(df_bruto)

    chave_id = para_snake_case(coluna_id)
    chave_pergunta = para_snake_case(coluna_pergunta)

    if chave_id not in df_canonico.columns or chave_pergunta not in df_canonico.columns:
        raise KeyError(
            "Colunas de gabarito não localizadas. "
            f"Tentado: id='{coluna_id}' -> '{chave_id}', "
            f"pergunta='{coluna_pergunta}' -> '{chave_pergunta}'. "
            f"Colunas disponíveis: {list(df_canonico.columns)}"
        )

    tabela = df_canonico[[chave_id, chave_pergunta]].rename(
        columns={chave_id: "id_avaliacao", chave_pergunta: "pergunta"}
    )
    # Preserva apenas registros com id não nulo e remove duplicidades.
    tabela = tabela.dropna(subset=["id_avaliacao"]).drop_duplicates(
        subset=["id_avaliacao"], keep="first"
    )
    return tabela


def enriquecer_pergunta(
    df_canonico: pd.DataFrame,
    aliases_resolvidos: dict[str, str | None],
    perguntas: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, str | None]]:
    """Junta a tabela de perguntas ao `df_canonico` pelo ID já resolvido.

    Retorna o `df_canonico` enriquecido (com coluna `pergunta`) e o
    `aliases_resolvidos` atualizado apontando `pergunta -> 'pergunta'`.
    """
    coluna_id = aliases_resolvidos.get("id_avaliacao")
    if not coluna_id or coluna_id not in df_canonico.columns:
        # Sem ID no fato, não há como agregar.
        return df_canonico, aliases_resolvidos

    df = df_canonico.copy()
    # Normaliza o tipo do id para o merge não perder correspondência.
    df["_id_join"] = df[coluna_id]
    perguntas_prep = perguntas.rename(columns={"id_avaliacao": "_id_join"}).copy()

    # Compatibiliza tipos: se um lado é int e o outro string, convertemos ambos
    # para string para maximizar o match.
    if df["_id_join"].dtype != perguntas_prep["_id_join"].dtype:
        df["_id_join"] = df["_id_join"].astype("string")
        perguntas_prep["_id_join"] = perguntas_prep["_id_join"].astype("string")

    df = df.merge(perguntas_prep, on="_id_join", how="left")
    df = df.drop(columns=["_id_join"])

    aliases_atualizados = dict(aliases_resolvidos)
    aliases_atualizados["pergunta"] = "pergunta"
    return df, aliases_atualizados
