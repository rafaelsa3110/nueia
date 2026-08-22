"""Gera o notebook `nb_avaliacao_subjetiva_coparito.ipynb` usando nbformat.

Executar da raiz do projeto:

    python build_notebook.py
"""

from __future__ import annotations

from pathlib import Path

import nbformat as nbf


NOTEBOOK_PATH = Path(__file__).resolve().parent / "nb_avaliacao_subjetiva_coparito.ipynb"


def _md(cell: str) -> nbf.NotebookNode:
    return nbf.v4.new_markdown_cell(cell)


def _code(cell: str) -> nbf.NotebookNode:
    return nbf.v4.new_code_cell(cell)


def construir_notebook() -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python"},
    }

    cells: list[nbf.NotebookNode] = []

    cells.append(_md(
        "# ETL — Avaliação Subjetiva do AV Coparito\n\n"
        "Notebook responsável por ler o `.xlsm` do Lakehouse (Fabric) **ou** de "
        "uma pasta local (VS Code / Colab), curar os dados, gerar Parquet, "
        "calcular os KPIs e opcionalmente persistir Delta.\n\n"
        "**Detecção automática do ambiente**: se `/lakehouse/default/Files` "
        "existir, usa o Lakehouse; caso contrário, usa a raiz do projeto.\n\n"
        "**Arquitetura Opção B**: o Streamlit reaproveita o mesmo motor de "
        "cálculo (`src/kpis.py`) para recalcular os KPIs após os filtros."
    ))

    cells.append(_md("## 1. Setup, detecção de ambiente e imports"))
    cells.append(_code(
        "from pathlib import Path\n"
        "import os\n"
        "import sys\n"
        "import json\n"
        "from datetime import datetime, timezone\n\n"
        "import numpy as np\n"
        "import pandas as pd\n"
        "import plotly.express as px\n"
        "import plotly.graph_objects as go\n\n"
        "# --- Detecção automática do ambiente (Fabric x local) ---\n"
        "# Define o caminho padrão do Lakehouse no Fabric\n"
        "fabric_path = Path('/lakehouse/default/Files')\n\n"
        "# Lógica: Se o diretório do Fabric existir, use-o.\n"
        "# Caso contrário, use o diretório de trabalho atual (CWD)\n"
        "# — funciona no VS Code, Colab, etc.\n"
        "base_path = fabric_path if fabric_path.exists() else Path.cwd()\n"
        "em_fabric = base_path == fabric_path\n\n"
        "# Nome do arquivo XLSM, da pasta onde ele está no Lakehouse e da aba dos KPIs.\n"
        "avaliacao_subjetiva_arquivo = "
        "'Avaliacao_Equipe_AV_Coparito_COPAR_(msg_sys_v.2.4)_(idx_v5).xlsm'\n"
        "avaliacao_subjetiva_pasta = 'avaliacao_subjetiva'\n"
        "avaliacao_subjetiva_aba = 'GPT-5.2 – config-v.5.2.a'\n\n"
        "# Caminho final do arquivo (Fabric OU local)\n"
        "avaliacao_subjetiva_path = base_path / avaliacao_subjetiva_pasta / avaliacao_subjetiva_arquivo\n"
        "print('Ambiente :', 'Fabric' if em_fabric else 'Local')\n"
        "print('Base path:', base_path)\n"
        "print('Arquivo  :', avaliacao_subjetiva_path)\n"
        "print('Aba KPIs :', avaliacao_subjetiva_aba)\n\n"
        "# --- Garante que `config` e `src` sejam importáveis ---\n"
        "# Estratégia:\n"
        "#   • No Fabric (Opção A da migração): `config/` e `src/` foram publicados em\n"
        "#     Notebook Resources -> builtin. Adicionamos `notebookutils.nbResPath/builtin`\n"
        "#     ao sys.path.\n"
        "#   • Local (VS Code / Colab): sobe até encontrar a pasta que contém `src/`.\n"
        "caminhos_codigo: list[str] = []\n\n"
        "if em_fabric:\n"
        "    try:\n"
        "        import notebookutils  # disponível apenas no runtime Fabric\n"
        "        resources_builtin = f\"{notebookutils.nbResPath}/builtin\"\n"
        "        caminhos_codigo.append(resources_builtin)\n"
        "    except ImportError:\n"
        "        # Fallback improvável: Fabric detectado mas notebookutils ausente.\n"
        "        pass\n\n"
        "for candidato in (Path().resolve(), *Path().resolve().parents):\n"
        "    if (candidato / 'src').exists():\n"
        "        caminhos_codigo.append(str(candidato))\n"
        "        break\n\n"
        "for caminho in caminhos_codigo:\n"
        "    if caminho and caminho not in sys.path:\n"
        "        sys.path.insert(0, caminho)\n\n"
        "print('sys.path (código):', caminhos_codigo)\n\n"
        "# Exporta o base_path para o módulo de configuração antes de importá-lo.\n"
        "os.environ.setdefault('AV_COPARITO_BASE_PATH', str(base_path))\n\n"
        "from config.config_coparito import (\n"
        "    CONFIG, IGQ5_WEIGHTS, CRITICAL_CRITERIA, KPI_TARGETS,\n"
        "    COLUMN_ALIASES, get_active_targets, resolver_ambiente,\n"
        "    SOURCE_FILE_PATH, CURATED_PARQUET_PATH,\n"
        ")\n"
        "from src.extracao import executar_extracao, listar_abas\n"
        "from src.transformacao import preparar_dataframe_curado\n"
        "from src.validacao import (\n"
        "    gerar_dq_resumo, gerar_dq_inconsistencias, gerar_etl_execucao_log,\n"
        "    verificar_percentuais,\n"
        ")\n"
        "from src.kpis import calcular_todos_kpis\n"
        "from src.persistencia import (\n"
        "    salvar_parquet, ler_e_validar_parquet, persistir_delta_opcional,\n"
        ")\n"
        "from src.utilitarios import hash_arquivo_sha256\n"
        "from src.visualizacoes import (\n"
        "    criar_grafico_qualidade, criar_heatmap_tema,\n"
        "    criar_grafico_falhas, criar_grafico_backlog,\n"
        ")\n\n"
        "PERSISTIR_DELTA = CONFIG['persistir_delta']  # False no MVP\n"
        "# Use os caminhos e a aba detectados no bloco acima\n"
        "# (mantém consistência com config_coparito).\n"
        "SOURCE_FILE = str(avaliacao_subjetiva_path)\n"
        "SOURCE_SHEET = avaliacao_subjetiva_aba\n"
        "CURATED_PARQUET = str(CURATED_PARQUET_PATH)\n\n"
        "# Aviso se a aba definida aqui divergir da que está em config_coparito.\n"
        "if SOURCE_SHEET != CONFIG['source_sheet']:\n"
        "    print(\n"
        "        f\"[aviso] Aba do notebook ({SOURCE_SHEET!r}) difere de \"\n"
        "        f\"CONFIG['source_sheet']={CONFIG['source_sheet']!r}.\"\n"
        "    )\n\n"
        "print()\n"
        "print('=== Ambiente resolvido ===')\n"
        "print(json.dumps(resolver_ambiente(), indent=2, ensure_ascii=False))\n"
        "print('Delta:', PERSISTIR_DELTA)"
    ))

    cells.append(_md("## 2. Inspeção da fonte e descoberta do cabeçalho"))
    cells.append(_code(
        "abas = listar_abas(SOURCE_FILE)\n"
        "print('Abas disponíveis:', abas)\n"
        "assert SOURCE_SHEET in abas, f'Aba {SOURCE_SHEET!r} não encontrada.'\n"
        "hash_origem = hash_arquivo_sha256(SOURCE_FILE)\n"
        "print('SHA-256 do arquivo:', hash_origem)"
    ))

    cells.append(_md("## 3. Extração e canonicalização das colunas"))
    cells.append(_code(
        "# `obrigatorias` lista campos mínimos para operar os KPIs principais.\n"
        "obrigatorias = [\n"
        "    'correcao_normativa', 'completude', 'clareza_concisao',\n"
        "    'encaminhamento', 'fontes_evidencias', 'seguranca_privacidade',\n"
        "]\n"
        "extracao = executar_extracao(\n"
        "    caminho=SOURCE_FILE,\n"
        "    aba=SOURCE_SHEET,\n"
        "    aliases=COLUMN_ALIASES,\n"
        "    obrigatorias=obrigatorias,\n"
        ")\n"
        "df_bruto = extracao['df_bruto']\n"
        "df_canonico = extracao['df_canonico']\n"
        "mapeamento_colunas = extracao['mapeamento_colunas']\n"
        "aliases_resolvidos = extracao['aliases_resolvidos']\n"
        "print(f'Linha de cabeçalho identificada: {extracao[\"linha_cabecalho\"]}')\n"
        "print(f'Linhas lidas: {len(df_bruto)}')\n"
        "print('Colunas canônicas resolvidas:')\n"
        "for logico, coluna in aliases_resolvidos.items():\n"
        "    print(f'  - {logico:32s} -> {coluna}')"
    ))

    cells.append(_md(
        "## 3.1 Enriquecimento opcional: agregar o texto do prompt\n\n"
        "Quando `CONFIG['enriquecer_pergunta']` é `True`, o texto do prompt é lido "
        "da aba `Prompt_Gabarito_Resposta` (configurada em `CONFIG['pergunta_lookup']`) "
        "e agregado ao dataframe canônico via ID compartilhado com a aba de KPIs.\n\n"
        "Se a aba ou a coluna não existir, o enriquecimento é ignorado com um aviso "
        "e o pipeline segue sem a coluna `pergunta`."
    ))
    cells.append(_code(
        "from src.extracao import (\n"
        "    AbaNaoEncontradaError,\n"
        "    enriquecer_pergunta,\n"
        "    ler_perguntas_por_id,\n"
        ")\n\n"
        "if CONFIG.get('enriquecer_pergunta', False):\n"
        "    cfg = CONFIG.get('pergunta_lookup', {}) or {}\n"
        "    try:\n"
        "        perguntas = ler_perguntas_por_id(\n"
        "            caminho=SOURCE_FILE,\n"
        "            aba=cfg.get('sheet', 'Prompt_Gabarito_Resposta'),\n"
        "            coluna_id=cfg.get('coluna_id', 'ID'),\n"
        "            coluna_pergunta=cfg.get('coluna_pergunta', 'Prompt'),\n"
        "        )\n"
        "        df_canonico, aliases_resolvidos = enriquecer_pergunta(\n"
        "            df_canonico, aliases_resolvidos, perguntas,\n"
        "        )\n"
        "        cobertura = df_canonico['pergunta'].notna().sum()\n"
        "        print(f'Perguntas agregadas: {cobertura}/{len(df_canonico)} '\n"
        "              f'({cobertura/len(df_canonico):.1%} de cobertura)')\n"
        "    except (AbaNaoEncontradaError, KeyError) as exc:\n"
        "        print(f'[aviso] Enriquecimento de pergunta ignorado: {exc}')\n"
        "else:\n"
        "    print('Enriquecimento de pergunta desativado em CONFIG.')"
    ))

    cells.append(_md("## 4. Transformação: normalização de escalas e derivadas"))
    cells.append(_code(
        "df_curado, inconsistencias = preparar_dataframe_curado(df_canonico, aliases_resolvidos)\n"
        "print('Linhas curadas:', len(df_curado))\n"
        "print('Inconsistências (textos desconhecidos):', len(inconsistencias))\n"
        "df_curado.head()"
    ))

    cells.append(_md("## 5. Validação e trilha de auditoria"))
    cells.append(_code(
        "dq_resumo = gerar_dq_resumo(df_bruto, df_curado, inconsistencias, aliases_resolvidos)\n"
        "dq_inconsistencias = gerar_dq_inconsistencias(inconsistencias)\n"
        "dq_resumo"
    ))

    cells.append(_md("## 6. Cálculo dos KPIs gerais (conferência)"))
    cells.append(_code(
        "metas = get_active_targets(CONFIG['current_phase'])\n"
        "resultados = calcular_todos_kpis(\n"
        "    df_curado, weights=IGQ5_WEIGHTS,\n"
        "    targets=metas, critical_criteria=CRITICAL_CRITERIA,\n"
        ")\n"
        "tabela_kpis = pd.DataFrame([\n"
        "    {\n"
        "        'KPI': r['codigo'], 'Nome': r['nome'],\n"
        "        'Resultado': r['resultado'], 'Meta': r['meta'],\n"
        "        'Δ meta': r['diferenca_para_meta'],\n"
        "        'Numerador': r['numerador'], 'Denominador': r['denominador'],\n"
        "        'Excluídos': r['excluidos'], 'Atingiu': r['atingiu_meta'],\n"
        "    } for r in resultados.values()\n"
        "])\n"
        "tabela_kpis"
    ))

    cells.append(_md("## 7. Visualizações de validação"))
    cells.append(_code(
        "criar_grafico_qualidade(resultados).show()"
    ))
    cells.append(_code(
        "criar_grafico_falhas(df_curado).show()"
    ))
    cells.append(_code(
        "criar_grafico_backlog(df_curado).show()"
    ))
    cells.append(_code(
        "criar_heatmap_tema(df_curado, CONFIG['min_group_size']).show()"
    ))

    cells.append(_md("## 8. Persistência em Parquet e revalidação"))
    cells.append(_code(
        "if CONFIG['exportar_parquet']:\n"
        "    destino = Path(CURATED_PARQUET)\n"
        "    destino.parent.mkdir(parents=True, exist_ok=True)\n"
        "    salvar_parquet(df_curado, destino)\n"
        "    df_relido = ler_e_validar_parquet(\n"
        "        destino,\n"
        "        esquema_minimo=['tema_principal', 'igq5_resposta', 'falha_critica'],\n"
        "        linhas_esperadas=len(df_curado),\n"
        "    )\n"
        "    print(f'Parquet gravado em: {destino}')\n"
        "    print(f'Linhas revalidadas: {len(df_relido)}')\n"
        "else:\n"
        "    print('Exportação Parquet desativada em CONFIG.')"
    ))

    cells.append(_md("## 9. Persistência Delta opcional"))
    cells.append(_code(
        "delta_status = persistir_delta_opcional(\n"
        "    df_curado,\n"
        "    nome_tabela=CONFIG['delta_tables']['fato'],\n"
        "    ativo=PERSISTIR_DELTA,\n"
        ")\n"
        "print(delta_status)"
    ))

    cells.append(_md("## 10. Log de execução"))
    cells.append(_code(
        "avisos = verificar_percentuais(resultados)\n"
        "status = 'ok' if not avisos else 'atenção'\n"
        "log = gerar_etl_execucao_log(\n"
        "    arquivo=SOURCE_FILE, aba=SOURCE_SHEET,\n"
        "    hash_arquivo=hash_origem,\n"
        "    linhas_lidas=len(df_bruto), linhas_curadas=len(df_curado),\n"
        "    versao_regras=CONFIG['kpi_ruleset_version'], status=status,\n"
        "    detalhes={'avisos': avisos},\n"
        ")\n"
        "log"
    ))

    cells.append(_md(
        "## 11. Próximos passos\n\n"
        "- A base curada Parquet está disponível para a aplicação Streamlit "
        "(`streamlit run streamlit_app.py`).\n"
        "- Ative `CONFIG['persistir_delta']=True` apenas quando o ambiente Spark/Delta estiver disponível.\n"
        "- Ajuste `COLUMN_ALIASES` em `config/config_coparito.py` se novos cabeçalhos aparecerem na planilha."
    ))

    nb.cells = cells
    return nb


def main() -> None:
    nb = construir_notebook()
    nbf.write(nb, NOTEBOOK_PATH)
    print(f"Notebook gerado em: {NOTEBOOK_PATH}")


if __name__ == "__main__":
    main()
