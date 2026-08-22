# Reuso do Dashboard em Outros Projetos

Este guia descreve o que precisa ser ajustado para reutilizar o painel Streamlit + ETL
em outros projetos do NUEIA, **assumindo que os indicadores (KPIs) e suas metas não
irão mudar**.

---

## Arquivo central de configuração

Um único arquivo concentra todos os parâmetros de projeto:

```
config/config_coparito.py
```

O notebook ETL, o `refresh_curated.py` e o `streamlit_app.py` leem tudo a partir dele —
inclusive nome do arquivo, subpasta e aba (não há mais duplicação em outros arquivos).

---

## Variáveis a ajustar

### Bloco 1 — Fonte de dados (caminhos e aba)

```python
# ~linhas 38-43
AVALIACAO_SUBJETIVA_ARQUIVO: str = "Avaliacao_Equipe_AV_Coparito_COPAR_...xlsm"  # nome do .xlsm
AVALIACAO_SUBJETIVA_PASTA:   str = "avaliacao_subjetiva"                          # subpasta onde o .xlsm está
AVALIACAO_SUBJETIVA_ABA:     str = "GPT-5.2 – config-v.5.2.a"                     # aba do .xlsm com os KPIs
CURATED_PARQUET_ARQUIVO:     str = "fato_avaliacao_subjetiva_coparito.parquet"    # nome do Parquet gerado
```

> **Observação:** `CONFIG['source_sheet']` deriva automaticamente de
> `AVALIACAO_SUBJETIVA_ABA` — basta alterar a constante. Não é necessário editar o
> dicionário `CONFIG` separadamente.

### Bloco 2 — Identidade do projeto

```python
# Dentro de CONFIG
"project_name":  "AV Coparito",        # nome exibido no cabeçalho do painel
"llm_model":     "ChatGPT 5.2",        # modelo de LLM usado pelo assistente avaliado
"current_phase": "piloto_controlado",  # fase de referência ao abrir o painel
                                       # Valores válidos:
                                       #   "piloto_controlado"
                                       #   "publico_interno_ampliado"
                                       #   "consolidacao_operacional"
```

### Bloco 3 — Aliases de colunas da planilha

Se a nova planilha tiver cabeçalhos diferentes dos do Coparito, ajuste o dicionário
`COLUMN_ALIASES` (~linha 210):

```python
COLUMN_ALIASES: dict[str, list[str]] = {
    "correcao_normativa": ["Avaliação da Resposta - Correção Normativa", ...],
    "completude":         ["Avaliação da Resposta - Completude", ...],
    "clareza_concisao":   [...],
    "encaminhamento":     [...],
    "fontes_evidencias":  [...],
    "seguranca_privacidade": [...],
    ...
}
```

Cada **chave** é o nome canônico interno (não alterar). Os **valores** são listas com
os possíveis cabeçalhos reais da planilha. Basta acrescentar o novo cabeçalho à lista
do critério correspondente.

---

## O que NÃO precisa mudar

Dado que KPIs e metas são os mesmos:

| Item | Motivo |
|---|---|
| `KPI_TARGETS`, `PHASE_TARGETS` | Metas iguais entre projetos |
| `IGQ5_WEIGHTS` | Pesos dos 6 critérios qualitativos |
| `CRITICAL_CRITERIA`, `QUALITATIVE_CRITERIA` | Critérios de negócio |
| `KPI_DEFINITIONS` | Definições textuais dos indicadores |
| `KPI_DIRECTION` | Direção das metas (maior/menor) |
| Todo `streamlit_app.py` | Genérico, sem referência a projeto específico |
| Todo `src/` | Lógica de negócio independente de projeto |

---

## Checklist para um novo projeto

1. Copiar a pasta `avaliacao_subjetiva_coparito/` com o novo nome.
2. Editar as variáveis do **Bloco 1** e **Bloco 2** em `config/config_coparito.py`.
3. Revisar `COLUMN_ALIASES` para os cabeçalhos da nova planilha.
4. Colocar o `.xlsm` na subpasta configurada em `AVALIACAO_SUBJETIVA_PASTA`.
5. Criar e ativar o ambiente virtual e instalar dependências:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
6. Gerar o Parquet curado:
   ```powershell
   python refresh_curated.py
   ```
7. Subir o painel:
   ```powershell
   python -m streamlit run streamlit_app.py
   ```

---

## Atualizar o painel após nova coleta de dados

Sempre que a planilha for atualizada:

```powershell
python refresh_curated.py
```

No navegador: menu **⋮** → **Clear cache** → **Rerun** (ou reiniciar o servidor).

---

*Gerado em 2026-08-21.*
