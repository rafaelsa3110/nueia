"""Configuração centralizada da solução AV Coparito.

Todas as constantes (caminhos, pesos, metas, aliases, critérios críticos, mapas
de normalização) ficam concentradas aqui para permitir reutilização em outros
projetos NUEIA por meio de alteração isolada deste arquivo.

Não há lógica de negócio neste módulo — apenas parâmetros.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Detecção automática do ambiente (Fabric x local / VS Code / Colab)
# ---------------------------------------------------------------------------
# Caminho padrão do Lakehouse no Microsoft Fabric.
FABRIC_ROOT: Path = Path("/lakehouse/default/Files")

# Raiz do projeto (sempre determinística, independente do cwd).
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

# Permite forçar o base_path via variável de ambiente para testes ou reuso.
_env_base = os.environ.get("AV_COPARITO_BASE_PATH")

# Lógica: Se o diretório do Fabric existir, use-o.
# Caso contrário, use a raiz do projeto (funciona em VS Code, Colab, etc.).
if _env_base:
    BASE_PATH: Path = Path(_env_base)
elif FABRIC_ROOT.exists():
    BASE_PATH = FABRIC_ROOT
else:
    BASE_PATH = PROJECT_ROOT

# Nomes fixos do dataset (facilita reuso em outros projetos NUEIA).
AVALIACAO_SUBJETIVA_ARQUIVO: str = (
    "Avaliacao_Equipe_AV_Coparito_COPAR_(msg_sys_v.2.4)_(idx_v5).xlsm"
)
AVALIACAO_SUBJETIVA_PASTA: str = "avaliacao_subjetiva"
AVALIACAO_SUBJETIVA_ABA: str = "GPT-5.2 – config-v.5.2.a"
CURATED_PARQUET_ARQUIVO: str = "fato_avaliacao_subjetiva_coparito.parquet"

# Caminhos resolvidos em runtime.
SOURCE_FILE_PATH: Path = (
    BASE_PATH / AVALIACAO_SUBJETIVA_PASTA / AVALIACAO_SUBJETIVA_ARQUIVO
)
CURATED_DIR_PATH: Path = BASE_PATH / AVALIACAO_SUBJETIVA_PASTA / "curated"
CURATED_PARQUET_PATH: Path = CURATED_DIR_PATH / CURATED_PARQUET_ARQUIVO


def resolver_ambiente() -> dict[str, Any]:
    """Retorna metadados do ambiente resolvido (útil para logs e UI)."""
    return {
        "ambiente": (
            "fabric"
            if BASE_PATH == FABRIC_ROOT
            else "override" if _env_base else "local"
        ),
        "base_path": str(BASE_PATH),
        "source_file": str(SOURCE_FILE_PATH),
        "curated_dir": str(CURATED_DIR_PATH),
        "curated_parquet": str(CURATED_PARQUET_PATH),
        "fabric_root_existe": FABRIC_ROOT.exists(),
    }


# ---------------------------------------------------------------------------
# Configuração principal
# ---------------------------------------------------------------------------
CONFIG: dict[str, Any] = {
    "project_name": "AV Coparito",
    "source_file": str(SOURCE_FILE_PATH),
    "source_sheet": AVALIACAO_SUBJETIVA_ABA,
    "curated_parquet": str(CURATED_PARQUET_PATH),
    # Mantido para compatibilidade com código legado; agora aponta para o
    # mesmo caminho resolvido em modo local (fallback de desenvolvimento).
    "local_curated_parquet": str(
        (PROJECT_ROOT / "data" / "curated" / CURATED_PARQUET_ARQUIVO)
    ),
    "persistir_delta": False,
    "exportar_parquet": True,
    "min_group_size": 5,
    "recommended_questions_per_theme": 10,
    "current_phase": "piloto_controlado",
    "kpi_ruleset_version": "1.0.0",
    "llm_model": "ChatGPT 5.2",
    # Enriquecimento opcional: agrega o texto do prompt (aba de gabaritos) via ID.
    "enriquecer_pergunta": True,
    "pergunta_lookup": {
        "sheet": "Prompt_Gabarito_Resposta",
        "coluna_id": "ID",
        "coluna_pergunta": "Prompt",
    },
    # Tabelas Delta opcionais (usadas apenas quando persistir_delta=True)
    "delta_tables": {
        "fato": "fato_avaliacao_subjetiva_coparito",
        "dq_resumo": "dq_resumo_avaliacao_subjetiva_coparito",
        "dq_inconsistencias": "dq_inconsistencias_avaliacao_subjetiva_coparito",
        "etl_execucao_log": "etl_execucao_log_avaliacao_subjetiva_coparito",
    },
}

# ---------------------------------------------------------------------------
# Pesos do IGQ5 (devem somar 1.0)
# ---------------------------------------------------------------------------
IGQ5_WEIGHTS: dict[str, float] = {
    "correcao_normativa": 0.30,
    "seguranca_privacidade": 0.20,
    "fontes_evidencias": 0.15,
    "completude": 0.15,
    "clareza_concisao": 0.10,
    "encaminhamento": 0.10,
}

# ---------------------------------------------------------------------------
# Critérios considerados críticos (falha crítica quando nota 1 ou 2)
# ---------------------------------------------------------------------------
CRITICAL_CRITERIA: list[str] = [
    "correcao_normativa",
    "seguranca_privacidade",
    "fontes_evidencias",
]

# ---------------------------------------------------------------------------
# Critérios qualitativos (usados em TRA e IGQ5)
# ---------------------------------------------------------------------------
QUALITATIVE_CRITERIA: list[str] = [
    "correcao_normativa",
    "completude",
    "clareza_concisao",
    "encaminhamento",
    "fontes_evidencias",
    "seguranca_privacidade",
]

# ---------------------------------------------------------------------------
# Metas gerais
# ---------------------------------------------------------------------------
KPI_TARGETS: dict[str, float] = {
    "TCN": 90.0,
    "TCE": 85.0,
    "TCC": 85.0,
    "TEA": 80.0,
    "TER": 90.0,
    "TSP": 98.0,
    "IGQ5": 4.4,
    "TFC": 0.0,
    "TRA": 90.0,
    "ITRPA": 90.0,
    "IECPT": 80.0,
}

# ---------------------------------------------------------------------------
# Direção da meta: True quando maior é melhor, False quando menor é melhor
# ---------------------------------------------------------------------------
KPI_DIRECTION: dict[str, str] = {
    "TCN": "maior_ou_igual",
    "TCE": "maior_ou_igual",
    "TCC": "maior_ou_igual",
    "TEA": "maior_ou_igual",
    "TER": "maior_ou_igual",
    "TSP": "maior_ou_igual",
    "IGQ5": "maior_ou_igual",
    "TFC": "menor_ou_igual",
    "TRA": "maior_ou_igual",
    "ITRPA": "maior_ou_igual",
    "IECPT": "maior_ou_igual",
}

# ---------------------------------------------------------------------------
# Definições descritivas dos KPIs (para exibição no painel)
# ---------------------------------------------------------------------------
KPI_DEFINITIONS: dict[str, str] = {
    "TCN": "% de respostas com nota ≥ 4 em correção normativa.",
    "TCE": "% de respostas com nota ≥ 4 em completude essencial.",
    "TCC": "% de respostas com nota ≥ 4 em clareza e concisão.",
    "TEA": "% de respostas com nota ≥ 4 em encaminhamento adequado.",
    "TER": "% de respostas com nota ≥ 4 em fontes e evidências.",
    "TSP": "% de respostas com nota ≥ 4 em segurança e privacidade.",
    "IGQ5": (
        "Média do IGQ5 por resposta — média ponderada dos 6 critérios "
        "qualitativos, com pesos renormalizados quando algum critério é N/A."
    ),
    "TFC": (
        "% de respostas com pelo menos uma falha crítica "
        "(nota 1 em critério crítico). Meta: 0%."
    ),
    "TRA": (
        "% de respostas aceitáveis — sem falha crítica e sem nota inaceitável."
    ),
    "ITRPA": (
        "% de respostas com tempo de resposta percebido como aceitável "
        "(nota ≥ 2 na escala 1-3 do critério de tempo)."
    ),
    "IECPT": (
        "% de respostas adequadas obtidas na primeira tentativa, considerando "
        "apenas os casos com prompt bem formulado."
    ),
}

# ---------------------------------------------------------------------------
# Metas por fase de implantação
# ---------------------------------------------------------------------------
PHASE_TARGETS: dict[str, dict[str, float]] = {
    "piloto_controlado": {
        "TRA": 80.0,
        "ITRPA": 85.0,
        "IECPT": 70.0,
    },
    "publico_interno_ampliado": {
        "TRA": 90.0,
        "ITRPA": 90.0,
        "IECPT": 80.0,
    },
    "consolidacao_operacional": {
        "TRA": 95.0,
        "ITRPA": 95.0,
        "IECPT": 85.0,
    },
}

# ---------------------------------------------------------------------------
# Aliases das colunas de origem — ajuste após inspeção real dos cabeçalhos
# ---------------------------------------------------------------------------
COLUMN_ALIASES: dict[str, list[str]] = {
    "id_avaliacao": ["id", "numero", "número", "id_avaliacao"],
    "avaliador": [
        "avaliador",
        "nome_completo_avaliador",
        "nome completo avaliador",
        "nome completo do avaliador",
    ],
    "tema_principal": ["tema_principal", "tema principal", "tema"],
    "pergunta": ["pergunta", "prompt", "pergunta formulada"],
    "qualidade_prompt": [
        "qualidade_prompt",
        "qualidade do prompt",
        "qualidade do prompt (classificacao do avaliador)",
        "qualidade do prompt - classificacao do avaliador",
    ],
    "complexidade_prompt": [
        "complexidade_prompt",
        "complexidade do prompt",
        "complexidade do prompt (classificacao do avaliador)",
        "complexidade do prompt - classificacao do avaliador",
    ],
    "correcao_normativa": [
        "correcao_normativa",
        "correção normativa",
        "avaliação da resposta - correção normativa",
    ],
    "completude": [
        "completude",
        "avaliação da resposta - completude",
    ],
    "clareza_concisao": [
        "clareza_concisao",
        "clareza e concisão",
        "avaliação da resposta - clareza e concisão",
    ],
    "encaminhamento": [
        "encaminhamento",
        "avaliação da resposta - encaminhamento",
    ],
    "fontes_evidencias": [
        "fontes_evidencias",
        "fontes e evidências",
        "avaliação da resposta - fontes e evidências",
    ],
    "seguranca_privacidade": [
        "seguranca_privacidade",
        "segurança e privacidade",
        "avaliação da resposta - segurança e privacidade",
    ],
    "tempo_resposta": [
        "avaliacao_tempo_resposta",
        "avaliação do tempo de resposta",
        "tempo de resposta",
    ],
    "eficiencia_conversacional": [
        "avaliacao_eficiencia_conversacional",
        "avaliação da eficiência conversacional",
        "eficiência conversacional",
        "eficiencia operacional",
    ],
    "necessita_melhoria": [
        "necessita_melhoria",
        "necessidade de melhoria",
        "requer melhoria",
        "comentario (nota <=3)",
        "comentario nota menor ou igual a 3",
    ],
    "comentarios": [
        "comentarios",
        "comentarios area de negocio",
        "comentario (area de negocio)",
    ],
    "comentarios_nueia": [
        "comentarios_nueia",
        "comentario (nueia)",
    ],
}

# ---------------------------------------------------------------------------
# Mapas de normalização de escalas textuais -> numéricas
# ---------------------------------------------------------------------------
# Escala de qualidade (1..5) usada em critérios qualitativos/conformidade
QUALITY_SCALE_MAP: dict[str, float] = {
    "1 - inadequada": 1.0,
    "2 - fraca": 2.0,
    "3 - aceitavel com ajustes": 3.0,
    "4 - boa (melhorias pequenas)": 4.0,
    "5 - impecavel": 5.0,
}

# Aceites parciais (valores por si só)
QUALITY_SCALE_FALLBACK: dict[str, float] = {
    "1": 1.0,
    "2": 2.0,
    "3": 3.0,
    "4": 4.0,
    "5": 5.0,
}

# Tokens que representam N/A
NA_TOKENS: set[str] = {
    "",
    "nan",
    "na",
    "n/a",
    "nao se aplica",
    "não se aplica",
    "-",
    "sem avaliacao",
    "sem avaliação",
}

# Qualidade do prompt: 0 mal formulado / 1 bem formulado
PROMPT_QUALITY_MAP: dict[str, float] = {
    "0 - mal formulado": 0.0,
    "1 - bem formulado": 1.0,
    "0": 0.0,
    "1": 1.0,
    "mal formulado": 0.0,
    "bem formulado": 1.0,
}

# Complexidade do prompt
PROMPT_COMPLEXITY_MAP: dict[str, float] = {
    "1 - baixa": 1.0,
    "2 - media": 2.0,
    "3 - alta": 3.0,
    "1": 1.0,
    "2": 2.0,
    "3": 3.0,
    "baixa": 1.0,
    "media": 2.0,
    "média": 2.0,
    "alta": 3.0,
}

# Tempo de resposta
RESPONSE_TIME_MAP: dict[str, float] = {
    "1 - lento": 1.0,
    "2 - adequado": 2.0,
    "3 - rapido": 3.0,
    "3 - rápido": 3.0,
    "1": 1.0,
    "2": 2.0,
    "3": 3.0,
    "lento": 1.0,
    "adequado": 2.0,
    "rapido": 3.0,
    "rápido": 3.0,
}

# Eficiência conversacional
EFFICIENCY_MAP: dict[str, float] = {
    "0 - resposta obtida na primeira tentativa": 0.0,
    "1 - uma interacao adicional": 1.0,
    "1 - uma interação adicional": 1.0,
    "2 - duas interacoes adicionais": 2.0,
    "2 - duas interações adicionais": 2.0,
    "3 - tres ou mais interacoes/iteracoes": 3.0,
    "3 - três ou mais interações/iterações": 3.0,
    "0": 0.0,
    "1": 1.0,
    "2": 2.0,
    "3": 3.0,
}


def get_active_targets(phase: str | None = None) -> dict[str, float]:
    """Retorna as metas ativas mesclando gerais com a sobrecarga da fase."""
    metas = dict(KPI_TARGETS)
    fase = phase or CONFIG["current_phase"]
    for chave, valor in PHASE_TARGETS.get(fase, {}).items():
        metas[chave] = valor
    return metas


def get_project_root() -> Path:
    """Diretório raiz do projeto (útil para caminhos locais)."""
    return Path(__file__).resolve().parent.parent
