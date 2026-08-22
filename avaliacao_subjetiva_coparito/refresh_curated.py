"""Refresh do Parquet curado a partir do `.xlsm` (equivalente à ETL do notebook,
sem visualizações). Uso: `python refresh_curated.py`."""

from __future__ import annotations

from pathlib import Path

from config.config_coparito import (
    COLUMN_ALIASES,
    CONFIG,
    CURATED_PARQUET_PATH,
    SOURCE_FILE_PATH,
    resolver_ambiente,
)
from src.extracao import (
    AbaNaoEncontradaError,
    enriquecer_pergunta,
    executar_extracao,
    ler_perguntas_por_id,
    listar_abas,
)
from src.persistencia import ler_e_validar_parquet, salvar_parquet
from src.transformacao import preparar_dataframe_curado
from src.utilitarios import hash_arquivo_sha256


OBRIGATORIAS = [
    "correcao_normativa", "completude", "clareza_concisao",
    "encaminhamento", "fontes_evidencias", "seguranca_privacidade",
]


def main() -> None:
    print("=== Ambiente ===")
    for k, v in resolver_ambiente().items():
        print(f"  {k}: {v}")

    source = str(SOURCE_FILE_PATH)
    aba = CONFIG["source_sheet"]
    abas = listar_abas(source)
    assert aba in abas, f"Aba {aba!r} não encontrada. Disponíveis: {abas}"
    print(f"\nSHA-256: {hash_arquivo_sha256(source)}")

    extracao = executar_extracao(
        caminho=source, aba=aba,
        aliases=COLUMN_ALIASES, obrigatorias=OBRIGATORIAS,
    )
    df_canonico = extracao["df_canonico"]
    aliases_resolvidos = extracao["aliases_resolvidos"]
    print(f"Linhas lidas: {len(extracao['df_bruto'])}")

    if CONFIG.get("enriquecer_pergunta", False):
        cfg = CONFIG.get("pergunta_lookup", {}) or {}
        try:
            perguntas = ler_perguntas_por_id(
                caminho=source,
                aba=cfg.get("sheet", "Prompt_Gabarito_Resposta"),
                coluna_id=cfg.get("coluna_id", "ID"),
                coluna_pergunta=cfg.get("coluna_pergunta", "Prompt"),
            )
            df_canonico, aliases_resolvidos = enriquecer_pergunta(
                df_canonico, aliases_resolvidos, perguntas,
            )
            cobertura = df_canonico["pergunta"].notna().sum()
            print(f"Perguntas agregadas: {cobertura}/{len(df_canonico)}")
        except (AbaNaoEncontradaError, KeyError) as exc:
            print(f"[aviso] Enriquecimento ignorado: {exc}")

    df_curado, inconsistencias = preparar_dataframe_curado(
        df_canonico, aliases_resolvidos,
    )
    print(f"Linhas curadas: {len(df_curado)} | inconsistências: {len(inconsistencias)}")

    destino = Path(CURATED_PARQUET_PATH)
    destino.parent.mkdir(parents=True, exist_ok=True)
    salvar_parquet(df_curado, destino)
    relido = ler_e_validar_parquet(
        destino,
        esquema_minimo=["tema_principal", "igq5_resposta", "falha_critica"],
        linhas_esperadas=len(df_curado),
    )
    print(f"\nParquet gravado: {destino}")
    print(f"Linhas revalidadas: {len(relido)}")


if __name__ == "__main__":
    main()
