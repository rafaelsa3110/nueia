"""Persistência da base curada em Parquet e, opcionalmente, em Delta.

A camada Delta é acionada apenas quando `PERSISTIR_DELTA=True` e o PySpark
está disponível. O comportamento padrão é gravar somente Parquet.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


def salvar_parquet(df: pd.DataFrame, caminho: str | Path) -> Path:
    """Salva o DataFrame em Parquet, criando diretórios necessários."""
    p = Path(caminho)
    p.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(p, index=False)
    return p


def ler_e_validar_parquet(
    caminho: str | Path,
    esquema_minimo: list[str] | None = None,
    linhas_esperadas: int | None = None,
) -> pd.DataFrame:
    """Relê o arquivo Parquet e valida esquema/quantidade."""
    p = Path(caminho)
    if not p.exists():
        raise FileNotFoundError(f"Parquet curado não encontrado: {p}")
    df = pd.read_parquet(p)
    if esquema_minimo:
        faltantes = [c for c in esquema_minimo if c not in df.columns]
        if faltantes:
            raise ValueError(f"Parquet curado sem colunas essenciais: {faltantes}")
    if linhas_esperadas is not None and len(df) != linhas_esperadas:
        raise ValueError(
            f"Divergência de contagem: esperado {linhas_esperadas} / lido {len(df)}"
        )
    return df


def persistir_delta_opcional(
    df: pd.DataFrame,
    nome_tabela: str,
    ativo: bool,
) -> dict[str, Any]:
    """Persiste tabela Delta usando Spark quando `ativo=True`.

    Silenciosamente retorna status "desativado" quando `ativo=False`. Se Spark
    não estiver disponível, retorna status "indisponivel" sem levantar erro.
    """
    if not ativo:
        return {"tabela": nome_tabela, "status": "desativado", "linhas": None}
    try:
        from pyspark.sql import SparkSession  # type: ignore
    except Exception as exc:  # pragma: no cover - depende do ambiente
        return {
            "tabela": nome_tabela,
            "status": "indisponivel",
            "erro": str(exc),
            "linhas": None,
        }
    spark = SparkSession.builder.getOrCreate()
    sdf = spark.createDataFrame(df)
    sdf.write.mode("overwrite").format("delta").saveAsTable(nome_tabela)
    linhas = spark.table(nome_tabela).count()
    return {"tabela": nome_tabela, "status": "ok", "linhas": int(linhas)}
