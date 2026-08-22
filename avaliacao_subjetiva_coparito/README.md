# Painel de KPIs do AV Coparito

Solução completa e reutilizável para ETL dos dados de avaliação subjetiva do
Assistente Virtual **Coparito** e monitoramento dos 11 KPIs por meio de uma
aplicação Streamlit.

Arquitetura: **Opção B** — o notebook cura os dados em Parquet e a aplicação
recalcula dinamicamente todos os KPIs após cada combinação de filtros
selecionada pelo usuário.

## 1. Objetivo

- Ingerir a planilha `.xlsm` do Lakehouse sem executar macros.
- Normalizar escalas textuais em números, preservando o valor original.
- Gerar base curada auditável em Parquet.
- Disponibilizar painel Streamlit com filtros e recálculo dinâmico dos KPIs.
- Manter o mesmo motor de cálculo (`src/kpis.py`) para notebook e Streamlit.
- Permitir persistência opcional em Delta sem alterar a lógica de negócio.

## 2. Arquitetura

```
Arquivo XLSM no Lakehouse
        ↓
Notebook nb_avaliacao_subjetiva_coparito.ipynb
        ↓
pandas DataFrame bruto → ETL / DQ → DataFrame curado
        ↓
Parquet em Files/avaliacao_subjetiva/curated/
        ↓
streamlit_app.py → filtros → df_filtrado
        ↓
src/kpis.calcular_todos_kpis(df_filtrado)
        ↓
Cartões, gráficos, tabelas, exportações
```

## 3. Estrutura de arquivos

```
avaliacao_subjetiva_coparito/
├── nb_avaliacao_subjetiva_coparito.ipynb   # gerado via build_notebook.py
├── build_notebook.py                        # script auxiliar (nbformat)
├── streamlit_app.py                         # aplicação Streamlit
├── requirements.txt
├── README.md
├── .gitignore
├── config/
│   └── config_coparito.py                  # parâmetros centralizados
├── src/
│   ├── __init__.py
│   ├── extracao.py
│   ├── transformacao.py
│   ├── validacao.py
│   ├── kpis.py                             # ÚNICA fonte das fórmulas
│   ├── filtros.py
│   ├── visualizacoes.py
│   ├── persistencia.py
│   └── utilitarios.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_transformacao.py
│   └── test_kpis.py
└── data/
    └── curated/                             # base curada local (dev)
```

## 4. Pré-requisitos

- Python 3.10+
- Dependências: `pip install -r requirements.txt`
- Para persistência Delta opcional: ambiente com PySpark e catálogo Delta
  (Microsoft Fabric ou similar).

## 5. Configuração do Lakehouse

Ajuste as chaves em `config/config_coparito.py`:

- `source_file`: caminho do `.xlsm` na seção `Files` do Lakehouse.
- `source_sheet`: aba de dados (`GPT-5.2 – config-v.5.2.a`).
- `curated_parquet`: destino do Parquet no Lakehouse.
- `local_curated_parquet`: fallback para desenvolvimento local.
- `persistir_delta`: `False` no MVP; ative com Spark disponível.
- `current_phase`: fase de implantação para as metas por fase.

## 6. Executando o notebook

1. Gere o `.ipynb` a partir da raiz:

   ```bash
   python build_notebook.py
   ```

2. Anexe o notebook ao Lakehouse no Microsoft Fabric.
3. Rode as células em ordem. A base curada será salva no caminho configurado.

## 7. Executando os testes

```bash
pytest tests/ -v
```

## 8. Executando o Streamlit local

```bash
streamlit run streamlit_app.py
```

Se a base curada Lakehouse não estiver acessível, a aplicação usará o
caminho local `data/curated/fato_avaliacao_subjetiva_coparito.parquet`.

## 9. Reutilização em outros projetos NUEIA

Para reutilizar em outro projeto:

1. Ajuste `config/config_coparito.py` (nome, arquivo, aba, aliases, pesos,
   metas e critérios críticos).
2. Mantenha o código de `src/` inalterado.
3. Renomeie títulos e nomes de artefatos onde couber.

## 10. Os 11 KPIs

| Código | Nome | Meta | Direção |
|--------|------|------|---------|
| TCN | Taxa de Conformidade Normativa | 90% | ↑ |
| TCE | Taxa de Completude Efetiva | 85% | ↑ |
| TCC | Taxa de Clareza e Concisão | 85% | ↑ |
| TEA | Taxa de Encaminhamento Adequado | 80% | ↑ |
| TER | Taxa de Evidências e Referências | 90% | ↑ |
| TSP | Taxa de Segurança e Privacidade | 98% | ↑ |
| IGQ5 | Índice Geral de Qualidade em 5D | 4,4 | ↑ |
| TFC | Taxa de Falhas Críticas | 0% | ↓ |
| TRA | Taxa de Respostas Aceitáveis | 90% | ↑ |
| ITRPA | Índice de Tempo de Resposta Percebido | 90% | ↑ |
| IECPT | Índice de Eficiência Conversacional em Prompts Técnicos | 80% | ↑ |

## 11. Tratamento de N/A

- N/A não entra no denominador de nenhum KPI.
- IGQ5 é calculado por resposta e renormaliza os pesos após remoção dos N/A.
- Ausência em um critério não elimina a linha de outros KPIs.
- Todas as ausências são contabilizadas na aba **Qualidade dos dados**.

## 12. Limitações conhecidas

- Aliases das colunas dependem do cabeçalho real da planilha. Após executar
  o notebook uma vez, ajuste `COLUMN_ALIASES` em `config/config_coparito.py`
  se necessário.
- Sem série temporal caso a origem não possua data.
- Ranking de avaliadores foi intencionalmente omitido por decisão de
  governança (o campo é apenas de rastreabilidade).

## 13. Persistência

- **Padrão:** Parquet em `Files/avaliacao_subjetiva/curated/`.
- **Opcional:** ative `persistir_delta=True` para gerar tabelas Delta.
  Requer PySpark. A aplicação Streamlit permanece independente do Delta.

## 14. Governança e segurança

- Não gravar credenciais no código.
- Não acessar o SharePoint na execução.
- Não executar macros; usar `engine="openpyxl"`.
- Não alterar o arquivo `.xlsm` de origem.
- Comentários são preservados como evidência de diagnóstico.
- Não há avaliação de desempenho individual.
- Todas as execuções produzem log com hash da origem, versão das regras e
  timestamp UTC.
