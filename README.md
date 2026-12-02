<p align="center">
<img width="200" height="200" alt="logo-vetor-risco" src="https://github.com/user-attachments/assets/1df5a034-f71c-48be-b56c-8cc319672997" />
</p>

<h1 style="font-size: 3em; font-weight: bold;">🦟 VetorRisco</h1>

Este repositório contém a etapa de análise de dados e monitorização interativa do projeto VetorRisco.

A aplicação utiliza dados públicos de saúde epidemiológica do Recife sobre arboviroses (Dengue, Zika e Chikungunya), permitindo mapear a distribuição espacial, avaliar perfis demográficos, analisar a gravidade dos casos e acompanhar indicadores clínicos.

## 📊 Arquitetura dos Dashboards

***Geral (general_overview.py / dashboard.py):** Visão macro dos indicadores e volume de ocorrências.*

***Clínico (clinical_dashboard.py):** Análise dos sintomas, confirmações laboratoriais e diagnósticos.*

***Gravidade (severity_dashboard.py):** Monitorização de internações, evolução dos casos e níveis de risco.*

***Demográfico (demographic_dashboard.py):** Distribuição por faixa etária, género e perfil populacional.*

***Geoespacial (map_dashboard.py):** Mapeamento territorial e concentração dos casos na cidade do Recife.*

***Justiça operacional (fairness_dashboard.py):** Comparação do MAE, RMSE, erro percentual e viés do modelo entre unidades de saúde e agravos.*

***Clusterização (clustering_dashboard.py):** Avaliação do agrupamento das unidades de saúde: cotovelo, silhueta e estabilidade por k, silhueta de cada unidade, variância da PCA, clusters do K-Means e do HDBSCAN em PC1 × PC2, escolha do filtro de ruído e comparação dos algoritmos. Lê os arquivos de `resultados_clusterizacao/` (gerados por `python ml/clusterizar.py`).*

***Classificação (classificacao_dashboard.py):** Avaliação da previsão de semanas com alta demanda por unidade de saúde: comparação de métricas entre modelos, curvas ROC, matriz de confusão do modelo vencedor e importância das variáveis. Lê os arquivos de `resultados_classificacao/` (gerados por `python ml/classificar_demanda.py`).*

## 📁 Modo de uso

**1. Clonar o repositório**

**2. Criar e ativar um ambiente virtual (Opcional, mas recomendado)**

python -m venv venv

**No Windows:**
venv\Scripts\activate

**No Linux/Mac:**
source venv/bin/activate

**3. Instalar as dependências**

pip install -r requirements.txt

**4. Executar a aplicação**

Para treinar o modelo e gerar as previsões, métricas e gráficos:

```bash
python ml/main.py
```

O script aceita as seguintes flags:

| Flag | Padrão | Descrição |
| --- | --- | --- |
| `--dados CAMINHO` | `data/dados_tratados` | Diretório com os dados tratados. |
| `--saida CAMINHO` | `previsoes_carga.csv` | Arquivo CSV onde serão salvas as previsões. |
| `--metricas CAMINHO` | `metricas_carga.json` | Arquivo JSON onde serão salvas as métricas. |
| `--horizonte N` | `1` | Horizonte de previsão em semanas. |
| `--graficos CAMINHO` | `graficos_classificacao` | Pasta onde serão salvos os gráficos. |
| `--quantil-graficos VALOR` | `0.98` | Quantil máximo exibido nos gráficos. |
| `--classificacao CAMINHO` | `resultados_classificacao` | Pasta para tabelas de classificação, comparação e SHAP. |

Exemplo com parâmetros personalizados:

```bash
python ml/main.py \
  --dados data/dados_tratados \
  --saida resultados/previsoes_carga.csv \
  --metricas resultados/metricas_carga.json \
  --horizonte 4 \
  --graficos resultados/graficos \
  --quantil-graficos 0.99 \
  --classificacao resultados/classificacao
```

A coluna `faixa_volume` das previsões (baixo, moderado, alto, muito alto) é
definida por limiares históricos: os quantis 0,50 / 0,75 / 0,90 das semanas de
treino com pelo menos uma notificação (hoje 2, 4 e 8 notificações). Ela **não**
vem de clusterização. `metricas_carga.json` traz os limiares, a acurácia e a
matriz de confusão entre faixa observada e faixa prevista.

Para executar a clusterização das unidades de saúde (detalhada abaixo):

```bash
python ml/clusterizar.py
```

| Flag | Padrão | Descrição |
| --- | --- | --- |
| `--dados CAMINHO` | `data/dados_tratados` | Diretório com os dados tratados. |
| `--saida CAMINHO` | `resultados_clusterizacao` | Pasta para CSVs, JSON e gráficos. |
| `--min-notificacoes N` | `30` | Mínimo de notificações para uma unidade ser agrupada. |
| `--anos ANO [ANO ...]` | todos | Anos considerados, ex.: `--anos 2023 2024 2025`. |

Para executar a classificação de semanas com alta demanda (detalhada abaixo):

```bash
python ml/classificar_demanda.py
```

O script lê os dados tratados em `data/dados_tratados` e salva o JSON de métricas e os gráficos diagnósticos em `resultados_classificacao/`.

## 🩹 Qualidade dos dados: códigos das unidades de saúde

Nos arquivos `dengue-2022.csv` e `dengue-2023.csv` o código CNES da unidade
perdeu os zeros à esquerda ("604" em vez de "0000604"). Assim a mesma unidade
aparecia como duas entidades, e a série de cada uma parecia começar ou terminar
na virada de 2023 para 2024. O carregamento (`normalizar_codigo_unidade`, em
`ml/data.py`) agora padroniza todos os códigos com 7 dígitos.

## 🧬 Clusterização das unidades de saúde

Código: `ml/clustering.py` (pipeline), `ml/clustering_plots.py` (gráficos) e
`ml/clusterizar.py` (execução).

### O que é agrupado

Cada linha é **uma unidade de saúde notificadora (código CNES)** com pelo menos
30 notificações entre 2022 e 2025: **62 de 453 unidades**, que somam **95% das
notificações**. Cada unidade é descrita por indicadores agregados. Pacientes e
casos individuais **não** são agrupados nem classificados.

Etapas: padronização → **filtro de ruído com HDBSCAN** (remove 13 unidades
atípicas) → PCA nas **49 unidades restantes** (82% das notificações) → K-Means
e DBSCAN no espaço PCA → gráficos sem as unidades atípicas (só o gráfico do
HDBSCAN as mostra, para identificar quais foram removidas).

### Variáveis

**Ativas** (entram na distância). Cada uma representa uma dimensão diferente do
perfil da unidade, e elas são pouco correlacionadas entre si:

| Variável | Significado |
| --- | --- |
| `log_notificacoes_semana` | Volume: log(1 + notificações por semana) |
| `prop_chikungunya` | Proporção das notificações que são de chikungunya |
| `taxa_hospitalizacao` | Proporção de hospitalizados (entre registros com o campo informado) |
| `idade_media` | Idade média dos pacientes notificados |
| `dispersao_territorial` | Entropia normalizada dos bairros de residência (0 = um só bairro; 1 = uniforme) |
| `crescimento_24_25` | log((notificações 2024–25 + 1) / (notificações 2022–23 + 1)) |

**Ilustrativas** (só descrevem os clusters): `taxa_confirmacao`,
`completude_registro`, `atraso_notificacao_mediano`,
`tempo_encerramento_mediano`, `cv_semanal` e `prop_zika`. Elas medem o processo
de notificação e registro, e não o perfil da unidade, ou são redundantes
(`cv_semanal` tem r = −0,55 com o volume). Com as 12 variáveis juntas (comparação
feita antes do filtro de ruído), a melhor silhueta do K-Means cai de 0,32 para
0,22, a estabilidade cai de 0,84 para 0,55 e o HDBSCAN marca pelo menos 42% das
unidades como ruído (contra 10% com as variáveis ativas). A comparação entre os
dois conjuntos fica registrada em `selecao_variaveis` no JSON.

**Excluídas:** `caso_grave` (14 casos) e `obito` (7 casos), raros demais para
diferenciar unidades; `prop_dengue`, que é o complemento de chikungunya + zika.
Não há variáveis categóricas, então a distância euclidiana é adequada.

### Pré-processamento e padronização

1. Imputação de ausentes pela mediana (`SimpleImputer`).
2. **Padronização z-score** (`StandardScaler`): (x − média) / desvio-padrão.
   K-Means, HDBSCAN e DBSCAN usam distância euclidiana. Sem padronizar,
   variáveis com escalas maiores (idade em anos, log do volume) dominariam as
   proporções (0–1).
3. Sensibilidade (pipeline completo: filtro → PCA → K-Means com k = 5): com
   `StandardScaler` a silhueta é 0,37 (13 atípicas), com `RobustScaler` é 0,34
   (10 atípicas) e com `MinMaxScaler` é 0,33 (7 atípicas). A estrutura não
   depende da escolha do escalonador.

### Filtro de ruído (HDBSCAN)

O HDBSCAN roda no espaço das 6 variáveis ativas padronizadas, **antes da PCA**,
e funciona como filtro. As unidades que ele marca como ruído (atípicas) não
entram na PCA, no K-Means, no DBSCAN nem nos gráficos. PCA e K-Means são
sensíveis a valores extremos: poucas unidades muito diferentes deslocam os
componentes e os centroides. Nos gráficos, elas apareciam como pontos soltos
que não pertenciam a nenhum grupo.

- Grade `min_cluster_size` ∈ {3,4,5,6,8} × `min_samples` ∈ {1,2,3,None}.
  Critério: maior silhueta entre configurações com ≥ 2 clusters e ruído ≤ 25%.
- Escolhido: `min_cluster_size=3`, `min_samples=3`. São **13 unidades atípicas
  (21%)**, com 4.693 notificações (13% do total). Restam **49 unidades**, com 82%
  das notificações.
- Por que são atípicas (maior desvio em relação às 49 unidades típicas, em
  z-score): 5 têm crescimento extremo em 2024–25 (z ≥ 3), 4 têm abrangência
  territorial muito concentrada (z ≤ −2,5), 2 têm proporção de chikungunya muito
  alta e 2 têm taxa de hospitalização fora do padrão.
- Unidades atípicas (CNES): 0000396, 0000655, 0000671, 0000779, 2517132,
  2517140, 2752824, 3374599, 6468918, 6488315, 7563736, 7890370 e 9384324.
  A lista também fica em `hdbscan.unidades_atipicas` no JSON e no CSV
  (`cluster_hdbscan = −1`).
- O gráfico `08_hdbscan_clusters_pca` mostra quais unidades foram removidas.
  Cada atípica aparece como um "×" cinza. A PCA é ajustada sem elas, então as
  atípicas são apenas projetadas em PC1 × PC2. Algumas aparecem no meio dos
  clusters porque o HDBSCAN as identifica no espaço completo das 6 variáveis,
  e PC1 × PC2 mostra só 55% da variância.

### Redução de dimensionalidade

PCA sobre as variáveis padronizadas das **49 unidades não atípicas**, mantendo o
**menor número de componentes com ≥ 80% da variância acumulada**: **4
componentes, 89,1%**. Antes do filtro, com as 62 unidades, eram 82,9%. O
K-Means e o DBSCAN rodam nesse espaço. A partição do K-Means no espaço PCA é a
mesma do espaço padronizado completo (ARI = 1,00). O t-SNE é usado **apenas
para visualização**.

#### Eixos dos gráficos de clusters

Os gráficos `07_kmeans_clusters_pca` e `08_hdbscan_clusters_pca` usam como eixos
os dois primeiros componentes principais:

- **PC1**: 30,2% da variância;
- **PC2**: 25,1% da variância.

Juntos, explicam 55% da variância. Cada componente é uma combinação linear das
6 variáveis ativas, e nenhum eixo representa uma variável específica.

O agrupamento usa os 4 componentes retidos e os gráficos mostram só os dois
primeiros; por isso alguns clusters parecem se sobrepor. A variância e as
cargas de todos os componentes ficam em `metricas_clusterizacao.json`
(`pca.variancia_por_componente` e `pca.cargas`).

Na legenda do gráfico `07_kmeans_clusters_pca`, cada cluster é identificado só
pelo número ("Cluster 1" a "Cluster 5"). O perfil de cada cluster está na
tabela de resultados abaixo.

No gráfico `10_tsne_clusters`, os eixos (dimensões 1 e 2 do t-SNE) **não
correspondem a variáveis**: o t-SNE só posiciona perto as unidades parecidas.
Por isso ele serve apenas para visualizar a separação dos clusters.

Os gráficos `06`, `07` e `10` não mostram as 13 unidades atípicas. O `08` as
mostra apenas para identificar quais foram removidas pelo filtro.

### Algoritmos e escolha de parâmetros

| Algoritmo | Como os parâmetros foram escolhidos | Resultado |
| --- | --- | --- |
| **HDBSCAN** (filtro) | No espaço padronizado, antes da PCA. Grade `min_cluster_size` ∈ {3,4,5,6,8} × `min_samples` ∈ {1,2,3,None}. Critério: maior silhueta entre configurações com ≥ 2 clusters e ruído ≤ 25% | `min_cluster_size=3`, `min_samples=3`: **13 unidades atípicas (21%)**, removidas. Entre as 49 restantes, 3 clusters: ambulatorial (38), pediátrico (7) e hospitalar (4) |
| **K-Means** | No espaço PCA das 49 unidades, k de 2 a 10. Critério: maior silhueta. Apoio: cotovelo e estabilidade (ARI médio em 30 subamostras de 80%) | **k = 5**, silhueta 0,37, estabilidade 0,86 |
| **DBSCAN** | No espaço PCA das 49 unidades, `min_samples=4`, eps entre o joelho e percentis da curva k-distância | eps = 1,30: 2 clusters (núcleo com 37 unidades e grupo hospitalar com 4) + 8 unidades de ruído (16%), silhueta 0,42 |

Comparação no mesmo espaço (PCA das 49 unidades):

| Algoritmo | Silhueta |
| --- | --- |
| K-Means | 0,37 |
| HDBSCAN | 0,36 |
| DBSCAN | 0,42 |

A silhueta do DBSCAN é maior porque ele descarta mais 8 unidades como ruído,
entre elas todo o grupo pediátrico, e separa só o núcleo e o grupo hospitalar.

A concordância entre K-Means e HDBSCAN é baixa (ARI = 0,27):

- o HDBSCAN junta em um único grupo ambulatorial (38 unidades) os clusters que
  o K-Means separa em alto volume, abrangência local e notificação recente;
- os grupos pediátrico e hospitalar aparecem nos dois algoritmos, com uma
  unidade de diferença.

### Resultados (K-Means, k = 5)

| Cluster | Unidades | Notificações | % hospitalização | Idade média | Dispersão territorial | Crescimento 24–25 (×) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 · Alto volume | 14 | 18.506 (62%) | 6,4 | 34,2 | 0,74 | 2,0 |
| 2 · Abrangência local | 14 | 5.103 | 6,0 | 33,5 | 0,52 | 1,6 |
| 3 · Notificação recente (2024–25) | 10 | 1.061 | 11,4 | 29,4 | 0,65 | 6,4 |
| 4 · Perfil pediátrico | 6 | 4.204 | 23,4 | 9,9 | 0,77 | 2,4 |
| 5 · Perfil hospitalar | 5 | 764 | 79,4 | 34,5 | 0,77 | 1,6 |
| Atípicas (filtro HDBSCAN, fora do K-Means) | 13 | 4.693 | 22,1 | 32,6 | 0,53 | 10,8 |

O percentual de notificações (62%) é calculado sobre as 49 unidades agrupadas
pelo K-Means.

O nome de cada cluster é gerado automaticamente a partir da variável ativa com
maior |z-score| médio. Os z-scores são calculados em relação às 49 unidades não
atípicas, e os perfis completos ficam em `metricas_clusterizacao.json`.

### Ressalvas

- A estrutura de grupos é **moderada** (silhueta 0,37 após o filtro; 0,32 sem
  ele): os clusters dividem um contínuo de perfis em segmentos úteis, e não são
  grupos naturalmente isolados.
- O filtro tira da segmentação 13 unidades, com 13% das notificações. Elas não
  pertencem a nenhum cluster e devem ser analisadas individualmente.
- Mesmo depois da correção dos códigos CNES, há sinais de que **parte do aumento
  observado a partir de 2024 vem da expansão da rede notificadora** (melhoria na
  coleta), e não só de mais transmissão:
  - o cluster "Notificação recente" reúne 10 unidades com ~6× mais notificações
    em 2024–25 do que em 2022–23;
  - 5 das unidades atípicas têm crescimento ainda mais extremo.
- Não há população por bairro nem por área de cobertura, então o volume é
  absoluto e não é uma taxa de incidência.

### Arquivos gerados (`resultados_clusterizacao/`)

| Arquivo | Conteúdo |
| --- | --- |
| `perfil_unidades.csv` | Variáveis, rótulos K-Means/HDBSCAN, probabilidade HDBSCAN, silhueta do K-Means (`silhueta_kmeans`) e coordenadas PCA e t-SNE por unidade. As atípicas têm `cluster_hdbscan = −1` e `cluster_kmeans = −1`, PC1/PC2 apenas projetados (a PCA é ajustada sem elas) e nenhuma coordenada t-SNE |
| `metricas_clusterizacao.json` | Relatório completo: variáveis, pré-processamento, buscas de parâmetros, comparações e perfis dos clusters |
| `graficos/*.png` | Gráficos numerados na ordem da análise |

## 🎯 Classificação de semanas com alta demanda

Código: `ml/classificar_demanda.py` (pipeline e modelagem) e `ml/classification_plots.py` (gráficos).

### O que é previsto

O objetivo é prever se cada unidade de saúde (código CNES) terá **alta demanda de notificações** na semana seguinte.

- **Definição de alta demanda:** Mais de 6 notificações na semana seguinte, conforme o artigo.
- **Variáveis:** CNES da unidade (categórica), ano, semana, mês, notificações defasadas (`lag_1`, `lag_2`, `lag_4`, `lag_8`), médias móveis (`media_4`, `media_8`) e tendência (`tendencia_4`).
- **Balanceamento:** SMOTE-NC aplicado somente ao conjunto de treino, tratando `unidade_saude` como categórica. O teste temporal mantém os dados reais e a proporção original.
- **Divisão treino/teste:** Corte cronológico (80% mais antigos para treino e 20% mais recentes para teste), antes do balanceamento.
- **Explicabilidade:** SHAP explica o modelo com maior F1 no teste. As contribuições das colunas one-hot do CNES são somadas para reportar a variável original `unidade_saude`. Para SVM, a explicação usa a margem de decisão; para os modelos com `predict_proba`, usa a probabilidade da classe alta.

### Modelos e resultados (conjunto de teste)

São treinados e comparados três algoritmos supervisionados:

| Modelo | Métricas |
| --- | --- |
| Regressão Logística | Calculadas em cada execução |
| Random Forest | Calculadas em cada execução |
| SVM (RBF) | Calculadas em cada execução |

As métricas anteriores foram produzidas antes da entrada do SMOTE-NC e não devem ser tratadas como resultados desta versão. A execução atualiza JSON e gráficos com os resultados medidos no conjunto de teste.

### Executar e conferir

Na raiz do projeto, instale as dependências e rode o classificador:

```bash
python -m pip install -r requirements.txt
python ml/classificar_demanda.py
```

O primeiro comando verifica se os pacotes necessários podem ser instalados. O segundo treina e avalia os três modelos, grava o relatório e gera os gráficos em `resultados_classificacao/`. Para uma checagem rápida de sintaxe antes do treinamento:

```bash
python -m compileall -q ml
```

Para recriar somente os gráficos a partir do JSON já existente, sem treinar novamente:

```bash
python ml/classification_plots.py
```

### Arquivos gerados (`resultados_classificacao/`)

| Arquivo | Conteúdo |
| --- | --- |
| `metricas_classificacao.json` | Métricas, matriz de confusão, contagens antes/depois do SMOTE-NC e importâncias SHAP |
| `graficos/01_comparacao_modelos.png` | Comparação das métricas de desempenho entre os três modelos |
| `graficos/02_curvas_roc.png` | Curvas ROC e valores de AUC |
| `graficos/03_matriz_confusao.png` | Matriz de confusão do modelo vencedor no teste |
| `graficos/04_importancia_variaveis.png` | Ranking de impactos médios absolutos SHAP |
| `graficos/05_shap_importancia.png` | Distribuição das contribuições SHAP por variável e amostra do teste |

## Conversão dos dados tratados para Parquet

O script `data/dados_tratados/converter_para_parquet.sh` usa o CLI do DuckDB
para converter os CSVs tratados. Ele cria um arquivo `.parquet` ao lado de
cada CSV e mantém os CSVs originais.

Para executar a conversão manualmente:

```bash
cd data/dados_tratados
bash converter_para_parquet.sh
```

Se os arquivos `.parquet` já existirem, remova-os antes de executar novamente:

```bash
rm -- data/dados_tratados/*.parquet
bash data/dados_tratados/converter_para_parquet.sh
```
