# Prompt Mestre para GitHub Copilot
## Arquitetura completa: ETL em notebook + aplicação Streamlit para monitoramento dos KPIs do AV Coparito

## 1. Papel e objetivo

Atue como arquiteto de software, engenheiro de dados e desenvolvedor Python sênior, com experiência em:

- Microsoft Fabric e OneLake;
- Lakehouse e notebooks Jupyter;
- pandas e openpyxl;
- Streamlit;
- Plotly;
- testes automatizados;
- governança, rastreabilidade e auditabilidade de dados;
- organização modular de projetos Python.

Crie uma solução completa, executável, modular e reutilizável para realizar o ETL dos dados de avaliação subjetiva do Assistente Virtual Coparito e disponibilizar uma aplicação Streamlit com painéis interativos para monitoramento dos KPIs definidos neste prompt.

A solução deverá seguir a **Opção B de arquitetura**:

1. o notebook realiza a ingestão, limpeza, normalização, validação e preparação da base curada;
2. a aplicação Streamlit lê a base curada;
3. após cada combinação de filtros escolhida pelo usuário, o Streamlit recalcula dinamicamente os KPIs sobre o subconjunto filtrado;
4. o notebook e o Streamlit utilizam exatamente o mesmo módulo de regras de negócio, evitando divergência entre cálculos;
5. a persistência em Delta deve ser opcional, desativada por padrão no MVP;
6. o formato Parquet deve ser a saída curada padrão para consumo pelo Streamlit, sem impedir evolução posterior para Delta.

Não gere apenas pseudocódigo ou exemplos isolados. Gere todos os artefatos descritos neste prompt, com código completo, comentários úteis, docstrings, tratamento de erros e instruções de execução.

---

## 2. Fonte dos dados

O arquivo de origem é:

`Avaliacao_Equipe_AV_Coparito_COPAR_(msg_sys_v.2.4)_(idx_v5).xlsm`

O arquivo estará disponível na seção `Files` de um Lakehouse no Microsoft Fabric. O notebook estará anexado ao Lakehouse.

A aba de dados a ser processada é:

`GPT-5.2 – config-v.5.2.a`

Não tente acessar diretamente o SharePoint durante a execução. Use os seguintes parâmetros no bloco central de configuração:

```python
SOURCE_FILE = "/lakehouse/default/Files/avaliacao_subjetiva/Avaliacao_Equipe_AV_Coparito_COPAR_(msg_sys_v.2.4)_(idx_v5).xlsm"
SOURCE_SHEET = "GPT-5.2 – config-v.5.2.a"
```

Mantenha o caminho, o nome da aba, as metas, os pesos, os critérios críticos, os nomes das saídas e o mapeamento de colunas em uma única estrutura de configuração. Não espalhe constantes pelo código.

---

## 3. Entregáveis obrigatórios

Crie a seguinte estrutura de projeto:

```text
avaliacao_subjetiva_coparito/
├── nb_avaliacao_subjetiva_coparito.ipynb
├── streamlit_app.py
├── requirements.txt
├── README.md
├── .gitignore
├── config/
│   └── config_coparito.py
├── src/
│   ├── __init__.py
│   ├── extracao.py
│   ├── transformacao.py
│   ├── validacao.py
│   ├── kpis.py
│   ├── filtros.py
│   ├── visualizacoes.py
│   ├── persistencia.py
│   └── utilitarios.py
├── tests/
│   ├── __init__.py
│   ├── test_transformacao.py
│   └── test_kpis.py
└── data/
    └── curated/
```

### 3.1 Notebook

Gere o notebook:

`nb_avaliacao_subjetiva_coparito.ipynb`

Ele será responsável por:

- ler o arquivo Excel no Lakehouse;
- inspecionar a aba e o esquema;
- executar o ETL em pandas;
- validar a qualidade dos dados;
- gerar a base curada;
- calcular os KPIs gerais para conferência;
- executar testes de consistência;
- salvar a base curada em Parquet;
- opcionalmente persistir saídas em Delta;
- gerar visualizações de validação no próprio notebook;
- registrar trilha de auditoria da execução.

### 3.2 Aplicação Streamlit

Gere:

`streamlit_app.py`

A aplicação será responsável por:

- carregar a base curada;
- disponibilizar filtros interativos;
- aplicar os filtros ao DataFrame;
- recalcular dinamicamente todos os KPIs sobre o subconjunto filtrado;
- exibir cartões, gráficos e tabelas;
- oferecer exportação dos resultados filtrados;
- mostrar claramente numerador, denominador, meta, diferença para a meta e exclusões por N/A.

### 3.3 Módulo compartilhado de regras

As fórmulas devem ficar exclusivamente em:

`src/kpis.py`

O notebook e a aplicação Streamlit devem importar as mesmas funções desse módulo.

Não duplique fórmulas de KPI em arquivos diferentes.

---

## 4. Arquitetura funcional

Implemente o seguinte fluxo:

```text
Arquivo XLSM no Lakehouse
        ↓
Notebook nb_avaliacao_subjetiva_coparito.ipynb
        ↓
pandas DataFrame bruto
        ↓
ETL, normalização e qualidade dos dados
        ↓
pandas DataFrame curado
        ↓
Parquet em Files/avaliacao_subjetiva/curated/
        ↓
Aplicação streamlit_app.py
        ↓
Filtros selecionados pelo usuário
        ↓
DataFrame filtrado
        ↓
Recálculo dinâmico dos KPIs por src/kpis.py
        ↓
Painéis, diagnóstico e exportações
```

A persistência Delta deverá ser opcional:

```python
PERSISTIR_DELTA = False
```

Quando `False`, a solução deve funcionar integralmente com pandas e Parquet.

Quando `True`, o notebook poderá converter os DataFrames curados para Spark e persistir tabelas Delta, sem alterar a lógica do ETL nem das fórmulas.

---

## 5. Configuração centralizada

Crie `config/config_coparito.py` com, no mínimo:

```python
from pathlib import Path

CONFIG = {
    "project_name": "AV Coparito",
    "source_file": "/lakehouse/default/Files/avaliacao_subjetiva/Avaliacao_Equipe_AV_Coparito_COPAR_(msg_sys_v.2.4)_(idx_v5).xlsm",
    "source_sheet": "GPT-5.2 – config-v.5.2.a",
    "curated_parquet": "/lakehouse/default/Files/avaliacao_subjetiva/curated/fato_avaliacao_subjetiva_coparito.parquet",
    "local_curated_parquet": "data/curated/fato_avaliacao_subjetiva_coparito.parquet",
    "persistir_delta": False,
    "exportar_parquet": True,
    "min_group_size": 5,
    "recommended_questions_per_theme": 10,
    "current_phase": "publico_interno_ampliado",
    "kpi_ruleset_version": "1.0.0",
}
```

Inclua também os pesos, metas, metas por fase, critérios críticos, aliases e nomes das tabelas Delta opcionais.

### 5.1 Pesos do IGQ5

```python
IGQ5_WEIGHTS = {
    "correcao_normativa": 0.30,
    "seguranca_privacidade": 0.20,
    "fontes_evidencias": 0.15,
    "completude": 0.15,
    "clareza_concisao": 0.10,
    "encaminhamento": 0.10,
}
```

### 5.2 Critérios críticos

```python
CRITICAL_CRITERIA = [
    "correcao_normativa",
    "seguranca_privacidade",
    "fontes_evidencias",
]
```

### 5.3 Metas gerais

```python
KPI_TARGETS = {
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
```

### 5.4 Metas por fase

```python
PHASE_TARGETS = {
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
```

---

## 6. Bibliotecas

### 6.1 Notebook e módulos de ETL

Use prioritariamente:

```python
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import unicodedata
import uuid

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
```

Use `pandas.read_excel()` com `engine="openpyxl"` para ler o arquivo `.xlsm` sem executar macros.

Não altere nem grave sobre o arquivo de origem.

Importe PySpark somente quando a persistência Delta estiver ativada.

### 6.2 Aplicação Streamlit

Use:

```python
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

from config.config_coparito import CONFIG, KPI_TARGETS, PHASE_TARGETS
from src.filtros import aplicar_filtros
from src.kpis import calcular_todos_kpis
from src.visualizacoes import (
    criar_grafico_qualidade,
    criar_heatmap_tema,
    criar_grafico_falhas,
    criar_grafico_backlog,
)
```

Use `st.cache_data` para o carregamento dos dados curados. Não aplique cache indevido a componentes que dependam do estado atual dos filtros.

### 6.3 `requirements.txt`

Inclua, sem fixar versões arbitrárias:

```text
streamlit
pandas
numpy
openpyxl
plotly
pyarrow
pytest
nbformat
```

Inclua dependências adicionais somente se forem realmente utilizadas.

---

## 7. Descoberta e mapeamento das colunas

Antes das transformações, o notebook deve:

1. validar a existência do arquivo;
2. listar as abas encontradas;
3. confirmar a aba `GPT-5.2 – config-v.5.2.a`;
4. ler uma amostra sem assumir a linha de cabeçalho;
5. identificar a linha real de cabeçalho quando houver linhas introdutórias;
6. mostrar os cabeçalhos originais;
7. remover espaços excedentes, quebras de linha e caracteres invisíveis;
8. criar nomes canônicos em `snake_case`;
9. preservar o dicionário `coluna_original -> coluna_canonica`;
10. mapear colunas por aliases controlados, nunca apenas pela posição.

Use como ponto de partida:

```python
COLUMN_ALIASES = {
    "id_avaliacao": ["id", "numero", "número", "id_avaliacao"],
    "avaliador": ["avaliador", "nome_completo_avaliador", "nome completo avaliador"],
    "tema_principal": ["tema_principal", "tema principal"],
    "pergunta": ["pergunta", "prompt", "pergunta formulada"],
    "qualidade_prompt": ["qualidade_prompt", "qualidade do prompt"],
    "complexidade_prompt": ["complexidade_prompt", "complexidade do prompt"],
    "correcao_normativa": ["correcao_normativa", "correção normativa"],
    "completude": ["completude"],
    "clareza_concisao": ["clareza_concisao", "clareza e concisão"],
    "encaminhamento": ["encaminhamento"],
    "fontes_evidencias": ["fontes_evidencias", "fontes e evidências"],
    "seguranca_privacidade": ["seguranca_privacidade", "segurança e privacidade"],
    "tempo_resposta": ["avaliacao_tempo_resposta", "avaliação do tempo de resposta", "tempo de resposta"],
    "eficiencia_conversacional": ["avaliacao_eficiencia_conversacional", "avaliação da eficiência conversacional", "eficiência conversacional", "eficiencia operacional"],
    "necessita_melhoria": ["necessita_melhoria", "necessidade de melhoria", "requer melhoria"],
    "comentarios": ["comentarios", "comentários"],
}
```

Após a inspeção real dos cabeçalhos, ajuste os aliases de forma explícita e documentada.

Se uma coluna indispensável não for localizada, interrompa o cálculo afetado com erro descritivo, mostrando os cabeçalhos encontrados e os aliases tentados.

---

## 8. Normalização das escalas

Crie funções genéricas, testadas e tolerantes apenas a pequenas variações legítimas de texto.

Preserve sempre:

- coluna textual original;
- coluna numérica normalizada;
- status da conversão;
- eventual mensagem de inconsistência.

### 8.1 Qualidade e conformidade

Mapeie:

- `1 - Inadequada` para `1`;
- `2 - Fraca` para `2`;
- `3 - Aceitável com ajustes` para `3`;
- `4 - Boa (melhorias pequenas)` para `4`;
- `5 - Impecável` para `5`;
- `Não se aplica`, `N/A` e vazio para `NaN`.

Textos desconhecidos não devem ser convertidos automaticamente. Registre-os em `dq_inconsistencias`.

### 8.2 Qualidade do prompt

- `0 - Mal formulado` para `0`;
- `1 - Bem formulado` para `1`.

### 8.3 Complexidade do prompt

- `1 - Baixa` para `1`;
- `2 - Média` para `2`;
- `3 - Alta` para `3`.

### 8.4 Tempo de resposta

- `1 - Lento` para `1`;
- `2 - Adequado` para `2`;
- `3 - Rápido` para `3`.

### 8.5 Eficiência conversacional

- `0 - Resposta obtida na primeira tentativa` para `0`;
- `1 - Uma interação adicional` ou variante equivalente para `1`;
- `2 - Duas interações adicionais` para `2`;
- `3 - Três ou mais interações/iterações` para `3`.

---

## 9. Regras de qualidade dos dados

Produza no notebook:

- `dq_resumo`;
- `dq_inconsistencias`;
- `etl_execucao_log`.

Registre, no mínimo:

- arquivo e aba processados;
- data e hora UTC;
- hash SHA-256 do arquivo, quando possível;
- quantidade de linhas lidas;
- quantidade de linhas curadas;
- duplicidades segundo a melhor chave disponível;
- campos obrigatórios ausentes;
- textos não reconhecidos;
- notas fora da escala;
- registros sem tema;
- quantidade e percentual de N/A por critério;
- registros não utilizados em cada KPI e respectivos motivos;
- status da execução;
- versão das regras.

Não descarte linhas silenciosamente. Uma ausência em determinado critério não deve eliminar a linha dos demais KPIs para os quais ela seja válida.

---

## 10. Fórmulas dos KPIs

Implemente todas as fórmulas em `src/kpis.py`.

Cada função deverá retornar, no mínimo:

```python
{
    "codigo": "TCN",
    "nome": "Taxa de Conformidade Normativa",
    "resultado": 0.0,
    "unidade": "%",
    "numerador": 0,
    "denominador": 0,
    "excluidos": 0,
    "meta": 90.0,
    "direcao_meta": "maior_ou_igual",
    "atingiu_meta": False,
    "diferenca_para_meta": 0.0,
}
```

Quando o denominador for zero, retorne `NaN` para o resultado e um status descritivo. Nunca retorne zero artificialmente.

### KPI 1: TCN

```text
TCN = notas 4 ou 5 em Correção normativa
      / notas válidas de 1 a 5 em Correção normativa
      × 100
```

Meta: `>= 90%`.

### KPI 2: TCE

```text
TCE = notas 4 ou 5 em Completude
      / notas válidas de 1 a 5 em Completude
      × 100
```

Meta: `>= 85%`.

### KPI 3: TCC

```text
TCC = notas 4 ou 5 em Clareza e concisão
      / notas válidas de 1 a 5 em Clareza e concisão
      × 100
```

Meta: `>= 85%`.

### KPI 4: TEA

```text
TEA = notas 4 ou 5 em Encaminhamento
      / notas válidas de 1 a 5 em Encaminhamento
      × 100
```

Exclua N/A do denominador. Meta: `>= 80%`.

### KPI 5: TER

```text
TER = notas 4 ou 5 em Fontes e evidências
      / notas válidas de 1 a 5 em Fontes e evidências
      × 100
```

Exclua N/A do denominador. Meta: `>= 90%`.

### KPI 6: TSP

```text
TSP = notas 4 ou 5 em Segurança e privacidade
      / notas válidas de 1 a 5 em Segurança e privacidade
      × 100
```

Exclua N/A do denominador. Meta: `>= 98%`.

### KPI 7: IGQ5

Calcule primeiro o índice por resposta:

```text
IGQ5_resposta = soma(nota_i × peso_i nos critérios aplicáveis)
                / soma(dos pesos aplicáveis)
```

Remova os critérios N/A e renormalize os pesos restantes em cada resposta.

Depois:

```text
IGQ5 = média dos IGQ5_resposta válidos
```

Meta: `>= 4,4`.

Retorne também média, mediana, mínimo, máximo, quartis e quantidade válida como estatísticas complementares, sem alterar a definição oficial.

### KPI 8: TFC

Uma resposta possui falha crítica quando ocorrer pelo menos uma condição:

- Correção normativa igual a 1 ou 2;
- Segurança e privacidade igual a 1 ou 2;
- Fontes e evidências igual a 1 ou 2, quando aplicável.

```text
TFC = respostas com pelo menos uma falha crítica
      / total de respostas avaliadas válidas
      × 100
```

Meta: `0%`.

Uma resposta com mais de uma falha deve ser contada apenas uma vez no numerador. Registre separadamente todos os motivos.

### KPI 9: TRA

Uma resposta é aceitável quando:

- todos os critérios aplicáveis de qualidade e conformidade possuem nota >= 3; e
- não existe falha crítica.

```text
TRA = respostas aceitáveis
      / respostas com pelo menos um critério qualitativo aplicável
      × 100
```

Meta: `>= 90%`.

Uma linha sem nenhum critério qualitativo aplicável não entra no denominador e deve ser sinalizada.

### KPI 10: ITRPA

```text
ITRPA = notas 2 ou 3 em tempo de resposta
        / notas válidas de 1 a 3 em tempo de resposta
        × 100
```

Meta: `>= 90%`.

### KPI 11: IECPT

Use somente prompts bem formulados, isto é, `qualidade_prompt == 1`.

```text
IECPT = eficiência conversacional igual a 0 entre prompts bem formulados
        / prompts bem formulados com eficiência válida
        × 100
```

Meta: `>= 80%`.

Mostre separadamente as exclusões por prompt mal formulado, eficiência ausente ou escala inválida.

---

## 11. Colunas derivadas por resposta

Crie na base curada:

- `igq5_resposta`;
- `falha_critica`;
- `motivos_falha_critica`;
- `resposta_aceitavel`;
- `possui_nota_3`;
- `possui_nota_1_ou_2`;
- `gera_backlog`;
- `criterios_backlog`;
- `quantidade_criterios_aplicaveis`;
- `linha_valida_para_igq5`;
- `linha_valida_para_tra`.

Regra do backlog:

```text
gera_backlog = existe pelo menos um critério aplicável com nota <= 3
```

Preserve integralmente os comentários originais da área de negócio.

---

## 12. Comportamento da aplicação Streamlit

### 12.1 Configuração da página

Use:

```python
st.set_page_config(
    page_title="Painel de KPIs do AV Coparito",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
```

### 12.2 Carregamento da base

Implemente uma função com `@st.cache_data` para carregar o Parquet curado.

A função deve:

1. tentar o caminho do Lakehouse configurado;
2. aceitar um caminho local de desenvolvimento como alternativa;
3. validar a existência e o esquema mínimo;
4. apresentar mensagem clara se a base curada ainda não tiver sido gerada;
5. não ler diretamente o Excel dentro do ciclo comum da aplicação.

### 12.3 Filtros

Crie filtros na barra lateral para os campos efetivamente existentes, incluindo, no mínimo:

- tema principal;
- complexidade do prompt;
- qualidade do prompt;
- faixa de nota ou situação de qualidade;
- somente falhas críticas;
- somente itens de backlog;
- somente respostas aceitáveis ou não aceitáveis.

O campo avaliador poderá ser oferecido apenas como filtro de rastreabilidade, sem ranking, comparação, pontuação individual ou avaliação de desempenho.

Inclua botões para:

- limpar filtros;
- aplicar seleção padrão;
- exportar a visão filtrada.

### 12.4 Recálculo dinâmico, Opção B

Após os filtros:

```python
df_filtrado = aplicar_filtros(df_curado, estado_filtros)
resultado_kpis = calcular_todos_kpis(
    df_filtrado,
    weights=IGQ5_WEIGHTS,
    targets=metas_ativas,
    critical_criteria=CRITICAL_CRITERIA,
)
```

Todo cartão, gráfico, tabela e resumo deve utilizar `df_filtrado` e `resultado_kpis`.

Não exiba KPI geral pré-calculado após o usuário aplicar filtros.

Mostre sempre:

- quantidade total antes dos filtros;
- quantidade após os filtros;
- filtros ativos;
- alerta quando a amostra filtrada for pequena;
- mensagem apropriada quando nenhum registro satisfizer os filtros.

---

## 13. Painéis da aplicação Streamlit

Organize a aplicação em abas:

```python
aba_executiva, aba_qualidade, aba_risco, aba_temas, aba_detalhes, aba_qualidade_dados = st.tabs([
    "Visão executiva",
    "Qualidade e conformidade",
    "Riscos e backlog",
    "Temas e complexidade",
    "Detalhamento",
    "Qualidade dos dados",
])
```

### 13.1 Visão executiva

Exiba:

- TRA;
- ITRPA;
- IECPT;
- TFC;
- IGQ5;
- total de respostas filtradas;
- número de falhas críticas;
- número de itens de backlog;
- temas cobertos;
- atendimento simultâneo dos critérios mínimos da fase atual.

Cada cartão deve mostrar:

- resultado;
- meta;
- diferença para a meta;
- denominador;
- status textual.

Na TFC, use lógica de delta invertida, pois menor é melhor.

### 13.2 Qualidade e conformidade

Crie gráfico de barras horizontais para:

- TCN;
- TCE;
- TCC;
- TEA;
- TER;
- TSP.

Exiba resultado, meta individual, diferença, numerador, denominador e N/A excluídos.

Não use gráfico de pizza.

### 13.3 Riscos e backlog

Inclua:

- TFC;
- quantidade absoluta de falhas críticas;
- critérios que causaram falhas;
- distribuição das notas 1, 2 e 3 por critério;
- backlog por tema e critério;
- tabela detalhada com pergunta, tema, notas, motivos e comentário, quando disponíveis.

### 13.4 Temas e complexidade

Inclua:

- quantidade de testes por tema;
- cobertura das complexidades baixa, média e alta;
- KPIs por tema somente quando o denominador atender `min_group_size`;
- aviso para temas com menos de 10 perguntas;
- comparação descritiva entre complexidades;
- relação descritiva entre qualidade do prompt e resultados, sem afirmar causalidade.

Não crie série temporal se a origem não possuir campo temporal confiável.

### 13.5 Detalhamento

Apresente DataFrame filtrável com:

- identificador;
- tema;
- pergunta, se disponível;
- classificações originais;
- notas normalizadas;
- IGQ5 por resposta;
- falha crítica;
- resposta aceitável;
- backlog;
- critérios afetados;
- comentários.

Inclua `st.download_button` para exportar a visão filtrada em CSV e, se viável, Parquet.

### 13.6 Qualidade dos dados

Exiba:

- resumo da execução do ETL;
- ausências por campo;
- N/A por critério;
- textos não reconhecidos;
- duplicidades;
- contagens de linhas;
- versão das regras;
- hash da origem, quando disponível;
- avisos que possam afetar a interpretação dos KPIs.

---

## 14. Visualizações

Centralize a criação dos gráficos em `src/visualizacoes.py`.

As funções devem receber DataFrames e parâmetros e retornar objetos Plotly, sem chamar diretamente `st.plotly_chart()`.

O arquivo `streamlit_app.py` será responsável por renderizar os objetos.

Use:

- barras horizontais;
- cartões;
- heatmaps;
- histogramas ou barras de distribuição;
- tabelas com formatação condicional;
- linhas apenas quando existir dimensão temporal confiável.

Use paleta acessível. Não dependa apenas de verde e vermelho. Inclua rótulos textuais de status.

---

## 15. Persistência

### 15.1 Saída padrão em Parquet

O notebook deverá salvar a base curada em:

```text
/lakehouse/default/Files/avaliacao_subjetiva/curated/fato_avaliacao_subjetiva_coparito.parquet
```

Use:

```python
df_curado.to_parquet(CURATED_PARQUET, index=False)
```

Depois da gravação:

- leia novamente o arquivo;
- compare a quantidade de linhas;
- valide colunas essenciais;
- registre o resultado no log.

### 15.2 Delta opcional

Somente se `PERSISTIR_DELTA = True`:

- converta os DataFrames pandas para Spark;
- grave tabelas Delta;
- valide a contagem após a persistência;
- registre a execução.

No MVP, não torne Delta requisito para o funcionamento do Streamlit.

---

## 16. Testes automatizados

### 16.1 `tests/test_transformacao.py`

Teste:

- normalização de acentos e espaços;
- mapeamento dos nomes de coluna;
- conversão das escalas;
- reconhecimento de N/A;
- rejeição de texto desconhecido;
- preservação do valor original.

### 16.2 `tests/test_kpis.py`

Use dados sintéticos isolados e teste:

1. todas as notas iguais a 5;
2. todos os critérios como N/A;
3. denominador zero;
4. falha crítica em um critério;
5. três falhas críticas na mesma resposta contadas uma única vez;
6. nota 3 sem falha crítica;
7. encaminhamento N/A com renormalização correta do IGQ5;
8. prompt mal formulado excluído do IECPT;
9. tempo lento;
10. pesos que não somam 1 gerando erro;
11. KPI percentual fora de 0 a 100 gerando falha de validação;
12. IGQ5 fora de 0 a 5 gerando falha de validação;
13. subconjunto filtrado produzindo KPI diferente do conjunto integral;
14. DataFrame vazio após filtros tratado sem erro.

Os dados sintéticos não devem ser persistidos nem combinados com os dados oficiais.

---

## 17. Validações matemáticas

Implemente verificações para garantir:

- percentuais entre 0 e 100;
- IGQ5 entre 0 e 5;
- numerador menor ou igual ao denominador;
- N/A fora do denominador;
- denominador zero retornando `NaN`;
- pesos do IGQ5 somando 1 na configuração;
- renormalização após retirada de N/A;
- uma resposta contada uma única vez na TFC;
- TRA excluindo linhas sem critério aplicável;
- IECPT usando somente prompts bem formulados;
- TFC utilizando apenas critérios críticos;
- identidade das fórmulas no notebook e no Streamlit por importação do mesmo módulo.

---

## 18. Segurança, privacidade e governança

- Não grave credenciais no código.
- Não acesse diretamente o SharePoint na execução.
- Não execute macros.
- Não altere o arquivo original.
- Não registre conteúdo integral de respostas em logs técnicos.
- Não exponha dados pessoais desnecessários no painel.
- Não gere ranking de avaliadores.
- Não avalie desempenho individual.
- Não descarte registros silenciosamente.
- Registre versão das regras, origem, aba, hash e momento da execução.
- Preserve comentários como evidência de diagnóstico, respeitando controles de acesso.

---

## 19. README

Crie `README.md` contendo:

1. objetivo da solução;
2. arquitetura;
3. estrutura dos arquivos;
4. pré-requisitos;
5. como configurar o caminho do Lakehouse;
6. como executar o notebook;
7. como executar os testes;
8. como iniciar o Streamlit;
9. como reutilizar a solução em outro projeto NUEIA;
10. descrição dos 11 KPIs;
11. tratamento de N/A;
12. limitações conhecidas;
13. persistência Parquet e opção Delta;
14. orientações de governança e segurança.

Use como comando de execução local da aplicação:

```bash
streamlit run streamlit_app.py
```

Não presuma que a publicação do Streamlit no ambiente corporativo já está configurada. Documente a implantação como etapa dependente do ambiente autorizado.

---

## 20. Reutilização em outros projetos NUEIA

A solução deverá permitir troca de:

- arquivo;
- aba;
- projeto;
- aliases;
- pesos;
- metas;
- fase;
- critérios críticos;
- campos de filtro;
- nomes de saída;
- caminhos de persistência.

Para reutilizar, o desenvolvedor deverá alterar principalmente `config/config_coparito.py`, sem modificar o núcleo das funções genéricas.

Evite nomes específicos do Coparito dentro das funções reutilizáveis. Use o nome do projeto apenas em configuração, títulos e nomes dos artefatos de implantação.

---

## 21. Critérios de aceite

A solução será aceita somente se:

- criar todos os artefatos solicitados;
- gerar `nb_avaliacao_subjetiva_coparito.ipynb` válido;
- gerar `streamlit_app.py` funcional;
- realizar o ETL em pandas a partir da aba indicada;
- salvar a base curada em Parquet;
- funcionar com `PERSISTIR_DELTA = False`;
- recalcular dinamicamente os KPIs após os filtros;
- utilizar o mesmo `src/kpis.py` no notebook e no Streamlit;
- calcular corretamente os 11 KPIs;
- tratar N/A corretamente;
- renormalizar os pesos do IGQ5;
- apresentar numeradores e denominadores;
- mostrar filtros ativos e tamanho da amostra;
- tratar DataFrame vazio sem erro;
- incluir testes automatizados;
- não criar ranking de avaliadores;
- não ocultar erros nem registros descartados;
- documentar pressupostos e limitações;
- não usar dados sintéticos nos resultados oficiais;
- não modificar o arquivo `.xlsm` de origem.

---

## 22. Forma de resposta esperada do GitHub Copilot

Produza o conteúdo integral de todos os arquivos.

Se não for possível criar diretamente o notebook `.ipynb`, gere um script auxiliar usando `nbformat` para criar o notebook com células Markdown e Python na ordem adequada.

No final da resposta:

1. liste os arquivos criados;
2. apresente a árvore do projeto;
3. informe quais parâmetros precisam ser ajustados;
4. liste eventuais aliases que dependem da inspeção dos cabeçalhos reais;
5. indique como executar o notebook, os testes e o Streamlit;
6. confirme que o Streamlit recalcula os KPIs após os filtros;
7. confirme que Delta permanece opcional;
8. confirme que notebook e aplicação compartilham o mesmo motor de cálculo.

Não encerre com pseudocódigo, tarefas pendentes genéricas ou trechos incompletos. Entregue uma primeira versão funcional e coerente da solução.
