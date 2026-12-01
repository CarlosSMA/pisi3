"""Aba de clusterização: avaliação do agrupamento das unidades de saúde.

Lê os resultados gerados por ``python ml/clusterizar.py`` (pasta
``resultados_clusterizacao``); a clusterização não é refeita aqui.
"""

import json
from pathlib import Path

import dash
import pandas as pd
import plotly.graph_objects as go
from dash import dash_table, dcc, html


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTADOS_PATH = PROJECT_ROOT / "resultados_clusterizacao"
METRICAS_PATH = RESULTADOS_PATH / "metricas_clusterizacao.json"
PERFIL_PATH = RESULTADOS_PATH / "perfil_unidades.csv"
ROTULO_RUIDO = -1

# Mesma paleta e mesma ordem dos gráficos de ml/clustering_plots.py: cada
# cluster tem sempre a mesma cor. O símbolo do marcador repete a identidade
# para quem não distingue as cores.
CORES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
SIMBOLOS = ["circle", "square", "diamond", "triangle-up", "triangle-down", "pentagon", "hexagon", "star"]
COR_NEUTRA = "#a3a29c"
COR_ATIPICA = "#475569"
TINTA = "#1e293b"
TINTA_SECUNDARIA = "#64748b"
GRADE = "#e2e8f0"
EIXO = "#cbd5e1"

PANEL = {
    "backgroundColor": "#ffffff",
    "borderRadius": "10px",
    "padding": "15px",
    "boxShadow": "0 2px 8px rgba(15, 23, 42, .08)",
}
LINHA = {"display": "flex", "gap": "20px", "flexWrap": "wrap", "marginBottom": "20px"}
CELULA = {**PANEL, "flex": "1", "minWidth": "450px"}
GRAFICO_CONFIG = {"displaylogo": False}


# ---------------------------------------------------------------------------
# Dados
# ---------------------------------------------------------------------------

def carregar_resultados():
    """Métricas (JSON) e perfil das unidades (CSV), ou ``(None, None)``."""
    if not METRICAS_PATH.exists() or not PERFIL_PATH.exists():
        return None, None
    with METRICAS_PATH.open("r", encoding="utf-8") as arquivo:
        metricas = json.load(arquivo)
    perfil = pd.read_csv(PERFIL_PATH, sep=";", dtype={"unidade_saude": str})
    return metricas, perfil


def _numero(valor, casas=2):
    """Número com vírgula decimal."""
    if valor is None:
        return "—"
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _rotulo_pc(metricas, indice):
    variancia = metricas["pca"]["variancia_por_componente"][indice]
    return f"PC{indice + 1} ({variancia:.0%} da variância)"


# ---------------------------------------------------------------------------
# Estilo comum dos gráficos
# ---------------------------------------------------------------------------

def _estilo(figura, titulo, eixo_x, eixo_y, subtitulo=None, altura=420, legenda=True):
    texto = titulo if not subtitulo else (
        f"{titulo}<br><span style='font-size:12px;color:{TINTA_SECUNDARIA}'>{subtitulo}</span>"
    )
    figura.update_layout(
        title={"text": texto, "x": 0, "xanchor": "left", "font": {"size": 16, "color": TINTA}},
        template="plotly_white",
        height=altura + (40 if legenda else 0),
        separators=",.",
        font={"family": "Segoe UI, sans-serif", "color": TINTA_SECUNDARIA, "size": 12},
        margin={"l": 60, "r": 30, "t": 80 if subtitulo else 60, "b": 100 if legenda else 55},
        xaxis_title=eixo_x,
        yaxis_title=eixo_y,
        showlegend=legenda,
        # Legenda embaixo do gráfico, para não cobrir o título e o subtítulo.
        legend={"orientation": "h", "yanchor": "top", "y": -0.2, "xanchor": "left", "x": 0},
        hoverlabel={"bgcolor": "#ffffff", "bordercolor": EIXO, "font": {"color": TINTA}},
    )
    figura.update_xaxes(gridcolor=GRADE, linecolor=EIXO, zeroline=False)
    figura.update_yaxes(gridcolor=GRADE, linecolor=EIXO, zeroline=False)
    return figura


def _vazio(titulo):
    figura = go.Figure()
    figura.add_annotation(text="Resultados da clusterização não encontrados", showarrow=False,
                          font={"color": TINTA_SECUNDARIA})
    figura.update_xaxes(visible=False)
    figura.update_yaxes(visible=False)
    return _estilo(figura, titulo, None, None, legenda=False)


# ---------------------------------------------------------------------------
# Gráficos
# ---------------------------------------------------------------------------

def grafico_cotovelo(metricas):
    kmeans = metricas["kmeans"]
    ks = sorted(int(k) for k in kmeans["por_k"])
    inercia = [kmeans["por_k"][str(k)]["inercia"] for k in ks]
    escolhido = kmeans["k_selecionado"]
    inercia_escolhido = kmeans["por_k"][str(escolhido)]["inercia"]

    figura = go.Figure(go.Scatter(
        x=ks, y=inercia, mode="lines+markers", name="Inércia",
        line={"color": CORES[0], "width": 2}, marker={"size": 8},
        hovertemplate="k = %{x}<br>Inércia: %{y:.1f}<extra></extra>",
    ))
    figura.add_trace(go.Scatter(
        x=[escolhido], y=[inercia_escolhido], mode="markers", hoverinfo="skip",
        marker={"size": 16, "color": CORES[0], "line": {"color": "#ffffff", "width": 2}},
    ))
    figura.add_annotation(x=escolhido, y=inercia_escolhido, text=f"k = {escolhido} (escolhido)",
                          showarrow=False, xanchor="left", yanchor="bottom", xshift=10, yshift=6,
                          font={"color": TINTA})
    figura.update_xaxes(dtick=1)
    return _estilo(figura, "Método do cotovelo", "Número de clusters (k)", "Inércia",
                   subtitulo="Soma das distâncias ao centro do cluster; quedas menores a partir do k escolhido",
                   legenda=False)


def grafico_silhueta_por_k(metricas):
    kmeans = metricas["kmeans"]
    ks = sorted(int(k) for k in kmeans["por_k"])
    escolhido = kmeans["k_selecionado"]
    series = [
        ("Silhueta média", "silhueta", CORES[0], "circle"),
        ("Estabilidade (ARI)", "estabilidade_ari", CORES[1], "square"),
    ]
    figura = go.Figure()
    for nome, chave, cor, simbolo in series:
        valores = [kmeans["por_k"][str(k)][chave] for k in ks]
        figura.add_trace(go.Scatter(
            x=ks, y=valores, mode="lines+markers", name=nome,
            line={"color": cor, "width": 2}, marker={"size": 8, "symbol": simbolo},
            hovertemplate=f"k = %{{x}}<br>{nome}: %{{y:.3f}}<extra></extra>",
        ))
        figura.add_annotation(x=ks[-1], y=valores[-1], text=nome, showarrow=False,
                              xanchor="left", xshift=8, font={"color": TINTA})
    figura.add_vline(x=escolhido, line_width=1, line_color=TINTA_SECUNDARIA)
    figura.add_annotation(x=escolhido, y=1, yref="y", text=f"k = {escolhido}", showarrow=False,
                          xanchor="left", xshift=6, yanchor="top", font={"color": TINTA})
    # Espaço à direita para os rótulos das linhas, sem marcas de k sem dados.
    figura.update_xaxes(tickvals=ks, range=[ks[0] - 0.5, ks[-1] + 2.5])
    figura.update_yaxes(range=[0, 1.02])
    return _estilo(figura, "Silhueta e estabilidade por k",
                   "Número de clusters (k)", "Valor (0 a 1)",
                   subtitulo="k escolhido pela maior silhueta; estabilidade em 30 subamostras de 80% das unidades")


def grafico_diagrama_silhueta(perfil):
    validos = perfil[perfil["cluster_kmeans"] != ROTULO_RUIDO]
    media = validos["silhueta_kmeans"].mean()
    figura = go.Figure()
    base, marcas, nomes = 0, [], []
    for posicao, cluster in enumerate(sorted(validos["cluster_kmeans"].unique())):
        grupo = validos[validos["cluster_kmeans"] == cluster].sort_values("silhueta_kmeans", ascending=False)
        y = list(range(base, base + len(grupo)))
        figura.add_trace(go.Bar(
            x=grupo["silhueta_kmeans"], y=y, orientation="h", name=f"Cluster {cluster}",
            marker={"color": CORES[posicao % len(CORES)], "line": {"width": 0}},
            customdata=grupo["unidade_saude"],
            hovertemplate=f"Cluster {cluster}<br>CNES %{{customdata}}<br>Silhueta: %{{x:.2f}}<extra></extra>",
        ))
        marcas.append(base + (len(grupo) - 1) / 2)
        nomes.append(f"Cluster {cluster}")
        base += len(grupo) + 2
    figura.add_vline(x=media, line_width=1, line_color=TINTA)
    figura.add_annotation(x=media, y=-1.5, text=f"média {_numero(media)}", showarrow=False,
                          xanchor="left", xshift=4, font={"color": TINTA})
    figura.update_layout(bargap=0.15)
    figura.update_yaxes(tickvals=marcas, ticktext=nomes, autorange="reversed", showgrid=False)
    figura.update_xaxes(range=[min(-0.1, validos["silhueta_kmeans"].min() - 0.05), 1])
    return _estilo(figura, "Silhueta de cada unidade (K-Means)", "Silhueta", None,
                   subtitulo="Valores próximos de 1: unidade bem encaixada no seu cluster; negativos: mais "
                             "parecida com outro cluster",
                   altura=460, legenda=False)


def grafico_variancia_pca(metricas):
    pca = metricas["pca"]
    variancia = [v * 100 for v in pca["variancia_por_componente"]]
    acumulada = [v * 100 for v in pca["variancia_acumulada"]]
    retidos = pca["n_componentes"]
    componentes = [f"PC{i + 1}" for i in range(len(variancia))]
    cores = [CORES[0] if i < retidos else COR_NEUTRA for i in range(len(variancia))]

    figura = go.Figure(go.Bar(
        x=componentes, y=variancia, name="Variância do componente",
        marker={"color": cores, "line": {"width": 0}},
        hovertemplate="%{x}: %{y:.1f}% da variância<extra></extra>",
    ))
    figura.add_trace(go.Scatter(
        x=componentes, y=acumulada, mode="lines+markers", name="Variância acumulada",
        line={"color": CORES[1], "width": 2}, marker={"size": 8, "symbol": "square"},
        hovertemplate="Até %{x}: %{y:.1f}%<extra></extra>",
    ))
    criterio = 80
    figura.add_hline(y=criterio, line_width=1, line_color=TINTA_SECUNDARIA)
    figura.add_annotation(x=componentes[-1], y=criterio, text=f"critério: {criterio}%", showarrow=False,
                          xanchor="right", yanchor="bottom", font={"color": TINTA_SECUNDARIA})
    figura.add_annotation(
        x=componentes[retidos - 1], y=acumulada[retidos - 1],
        text=f"{retidos} componentes retidos: {_numero(acumulada[retidos - 1], 1)}%",
        showarrow=False, xanchor="right", yanchor="bottom", xshift=-8, yshift=8, font={"color": TINTA},
    )
    figura.update_yaxes(range=[0, 105], ticksuffix="%")
    figura.update_layout(bargap=0.35)
    return _estilo(figura, "Variância explicada pela PCA", "Componente principal", "Variância explicada",
                   subtitulo=f"PCA ajustada nas {metricas['n_unidades_apos_filtro']} unidades não atípicas")


def grafico_clusters_pca(metricas, perfil, algoritmo):
    coluna = f"cluster_{algoritmo}"
    validos = perfil[perfil[coluna] != ROTULO_RUIDO]
    figura = go.Figure()
    for posicao, cluster in enumerate(sorted(validos[coluna].unique())):
        grupo = validos[validos[coluna] == cluster]
        figura.add_trace(go.Scatter(
            x=grupo["pc1"], y=grupo["pc2"], mode="markers", name=f"Cluster {cluster}",
            marker={"size": 10, "color": CORES[posicao % len(CORES)], "symbol": SIMBOLOS[posicao % len(SIMBOLOS)],
                    "line": {"color": "#ffffff", "width": 1}},
            customdata=grupo["unidade_saude"],
            hovertemplate=f"Cluster {cluster}<br>CNES %{{customdata}}<br>"
                          f"PC1 %{{x:.2f}} · PC2 %{{y:.2f}}<extra></extra>",
        ))
    n_atipicas = metricas["n_unidades_atipicas"]
    if algoritmo == "hdbscan":
        atipicas = perfil[perfil[coluna] == ROTULO_RUIDO]
        figura.add_trace(go.Scatter(
            x=atipicas["pc1"], y=atipicas["pc2"], mode="markers", name="Atípicas (removidas)",
            marker={"size": 10, "color": COR_ATIPICA, "symbol": "x", "line": {"color": "#ffffff", "width": 1}},
            customdata=atipicas["unidade_saude"],
            hovertemplate="Atípica, removida pelo filtro<br>CNES %{customdata}<br>"
                          "PC1 %{x:.2f} · PC2 %{y:.2f}<extra></extra>",
        ))
        titulo = "Clusters do HDBSCAN e unidades atípicas"
        subtitulo = (f"{len(validos)} unidades nos clusters; {n_atipicas} atípicas (×) removidas antes "
                     f"da PCA e projetadas só para identificação")
    else:
        titulo = "Clusters do K-Means"
        subtitulo = f"{len(validos)} unidades; {n_atipicas} atípicas removidas pelo HDBSCAN"
    figura.update_layout(hovermode="closest", hoverdistance=25)
    return _estilo(figura, titulo, _rotulo_pc(metricas, 0), _rotulo_pc(metricas, 1),
                   subtitulo=subtitulo, altura=460)


def grafico_filtro_hdbscan(metricas):
    hdbscan = metricas["hdbscan"]
    grade = pd.DataFrame(hdbscan["grade"]).dropna(subset=["silhueta"])
    grade["min_samples"] = grade["min_samples"].apply(lambda v: "padrão" if pd.isna(v) else str(int(v)))
    grade["configuracao"] = ("min_cluster_size=" + grade["min_cluster_size"].astype(str)
                             + ", min_samples=" + grade["min_samples"])
    # Configurações diferentes com o mesmo resultado viram um único ponto.
    grade["silhueta_arred"] = grade["silhueta"].round(6)
    pontos = (grade.groupby(["ruido_pct", "silhueta_arred", "n_clusters", "n_ruido"], as_index=False)
              .agg(silhueta=("silhueta", "first"), configuracoes=("configuracao", "<br>".join)))
    escolha = hdbscan["selecionado"]
    eh_escolha = (pontos["ruido_pct"].round(6) == round(escolha["ruido_pct"], 6)) & \
                 (pontos["silhueta_arred"] == round(escolha["silhueta"], 6))

    figura = go.Figure()
    for nome, selecao, cor, tamanho, simbolo in [
        ("Demais configurações", ~eh_escolha, COR_NEUTRA, 10, "circle"),
        ("Configuração escolhida", eh_escolha, CORES[0], 16, "diamond"),
    ]:
        grupo = pontos[selecao]
        figura.add_trace(go.Scatter(
            x=grupo["ruido_pct"], y=grupo["silhueta"], mode="markers", name=nome,
            marker={"size": tamanho, "color": cor, "symbol": simbolo, "line": {"color": "#ffffff", "width": 1.5}},
            customdata=grupo[["configuracoes", "n_clusters", "n_ruido"]],
            hovertemplate="%{customdata[0]}<br>Clusters: %{customdata[1]}<br>"
                          "Ruído: %{customdata[2]} unidades (%{x:.1f}%)<br>Silhueta: %{y:.3f}<extra></extra>",
        ))
    limite = 25
    figura.add_vline(x=limite, line_width=1, line_color=TINTA_SECUNDARIA)
    figura.add_annotation(x=limite, y=1, yref="paper", text=f"limite de ruído: {limite}%", showarrow=False,
                          xanchor="left", xshift=6, yanchor="top", font={"color": TINTA_SECUNDARIA})
    figura.add_annotation(x=escolha["ruido_pct"], y=escolha["silhueta"],
                          text=f"{escolha['n_ruido']} atípicas, {escolha['n_clusters']} clusters",
                          showarrow=False, xanchor="right", xshift=-12, font={"color": TINTA})
    figura.update_xaxes(ticksuffix="%")
    return _estilo(figura, "Filtro de ruído: escolha do HDBSCAN",
                   "Unidades marcadas como ruído (%)", "Silhueta (sem o ruído)",
                   subtitulo="Cada ponto é uma configuração da grade; escolhida a maior silhueta "
                             "com ruído até o limite")


def tabela_comparacao(metricas):
    linhas = []
    for item in metricas["comparacao"]:
        ruido = item["n_ruido"] if item["n_ruido"] is not None else "—"
        parametros = item["parametros"]
        if item["algoritmo"] == "HDBSCAN":
            # O ruído do HDBSCAN foi removido antes da PCA (filtro); as métricas
            # da linha são das unidades que sobraram.
            ruido = f"{metricas['n_unidades_atipicas']} (filtro)"
            parametros = parametros.split(" (filtro")[0]
        linhas.append({
            "Algoritmo": item["algoritmo"],
            "Parâmetros": parametros,
            "Clusters": item["n_clusters"] if item["n_clusters"] is not None else "—",
            "Ruído": ruido,
            "Silhueta": _numero(item["silhueta"], 3),
            "Davies-Bouldin": _numero(item["davies_bouldin"], 3),
            "Calinski-Harabasz": _numero(item["calinski_harabasz"], 1),
        })
    return linhas


def _kpis(metricas):
    kmeans = metricas["kmeans"]
    k = kmeans["k_selecionado"]
    pca = metricas["pca"]
    itens = [
        ("Unidades analisadas", str(metricas["n_unidades_agrupadas"]),
         f"de {metricas['n_unidades_total']}; {metricas['notificacoes_cobertas_pct']:.0f}% das notificações"),
        ("Unidades atípicas", str(metricas["n_unidades_atipicas"]),
         f"{metricas['hdbscan']['atipicas_pct']:.0f}%, removidas pelo HDBSCAN"),
        ("Componentes retidos", str(pca["n_componentes"]),
         f"{_numero(pca['variancia_retida'] * 100, 1)}% da variância"),
        ("Clusters (K-Means)", str(k), "maior silhueta entre k = 2 e 10"),
        ("Silhueta", _numero(kmeans["por_k"][str(k)]["silhueta"]), "de −1 a 1; maior é melhor"),
        ("Estabilidade (ARI)", _numero(kmeans["por_k"][str(k)]["estabilidade_ari"]), "de 0 a 1; maior é melhor"),
    ]
    return [
        html.Div(
            [
                html.P(titulo, style={"margin": "0", "color": TINTA_SECUNDARIA}),
                html.H2(valor, style={"margin": "6px 0", "color": TINTA}),
                html.P(detalhe, style={"margin": "0", "fontSize": "12px", "color": TINTA_SECUNDARIA}),
            ],
            style={**PANEL, "flex": "1", "minWidth": "160px", "textAlign": "center"},
        )
        for titulo, valor, detalhe in itens
    ]


# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

def _grafico(id_grafico):
    return dcc.Graph(id=id_grafico, config=GRAFICO_CONFIG)


def _secao(titulo):
    return html.H3(titulo, style={"color": TINTA, "margin": "10px 0 12px"})


app = dash.Dash(__name__)
app.title = "Clusterização das unidades de saúde"

app.layout = html.Div(
    style={"backgroundColor": "#f4f6f9", "fontFamily": "Segoe UI, sans-serif", "padding": "25px"},
    children=[
        html.H1("Clusterização das unidades de saúde", style={"color": TINTA}),
        html.P(
            "Agrupamento das unidades notificadoras (CNES) com pelo menos 30 notificações entre "
            "2022 e 2025. Etapas: padronização → filtro de ruído com HDBSCAN → PCA → K-Means.",
            style={"color": TINTA_SECUNDARIA},
        ),
        html.Div(id="cluster-aviso"),
        html.Div(id="cluster-kpis", style={**LINHA, "gap": "16px"}),
        _secao("Escolha do número de clusters"),
        html.Div(style=LINHA, children=[
            html.Div(_grafico("grafico-cotovelo"), style=CELULA),
            html.Div(_grafico("grafico-silhueta-k"), style=CELULA),
        ]),
        _secao("Qualidade do agrupamento e redução de dimensionalidade"),
        html.Div(style=LINHA, children=[
            html.Div(_grafico("grafico-silhueta-unidades"), style=CELULA),
            html.Div(_grafico("grafico-variancia-pca"), style=CELULA),
        ]),
        _secao("Clusters no plano PC1 × PC2"),
        html.Div(style=LINHA, children=[
            html.Div(_grafico("grafico-clusters-kmeans"), style=CELULA),
            html.Div(_grafico("grafico-clusters-hdbscan"), style=CELULA),
        ]),
        _secao("Filtro de ruído e comparação dos algoritmos"),
        html.Div(style=LINHA, children=[
            html.Div(_grafico("grafico-filtro-hdbscan"), style=CELULA),
            html.Div(style=CELULA, children=[
                html.H4("Comparação dos algoritmos", style={"color": TINTA, "margin": "4px 0"}),
                html.P(id="cluster-comparacao-nota",
                       style={"color": TINTA_SECUNDARIA, "fontSize": "13px", "marginTop": "0"}),
                dash_table.DataTable(
                    id="tabela-comparacao-clusters",
                    columns=[{"name": nome, "id": nome} for nome in [
                        "Algoritmo", "Parâmetros", "Clusters", "Ruído",
                        "Silhueta", "Davies-Bouldin", "Calinski-Harabasz",
                    ]],
                    data=[],
                    style_table={"overflowX": "auto"},
                    style_header={"backgroundColor": "#0f172a", "color": "#ffffff", "fontWeight": "600"},
                    style_cell={"textAlign": "left", "padding": "8px", "whiteSpace": "normal",
                                "height": "auto", "fontFamily": "Segoe UI, sans-serif", "fontSize": "13px"},
                    style_cell_conditional=[{"if": {"column_id": "Parâmetros"}, "minWidth": "140px"}],
                ),
                html.P(
                    "Ruído em número de unidades. Silhueta e Calinski-Harabasz: maior é melhor. "
                    "Davies-Bouldin: menor é melhor.",
                    style={"color": TINTA_SECUNDARIA, "fontSize": "12px", "marginTop": "10px"},
                ),
            ]),
        ]),
    ],
)


def atualizar_dashboard():
    metricas, perfil = carregar_resultados()
    if metricas is None:
        aviso = html.Div(
            "Execute python ml/clusterizar.py para gerar os resultados da clusterização.",
            style={
                "backgroundColor": "#fff7ed",
                "color": "#9a3412",
                "border": "1px solid #fed7aa",
                "borderRadius": "8px",
                "padding": "12px",
                "marginBottom": "20px",
            },
        )
        return (aviso, [], _vazio("Método do cotovelo"), _vazio("Silhueta e estabilidade por k"),
                _vazio("Silhueta de cada unidade"), _vazio("Variância explicada pela PCA"),
                _vazio("Clusters do K-Means"), _vazio("Clusters do HDBSCAN"),
                _vazio("Filtro de ruído"), "", [])

    return (
        None,
        _kpis(metricas),
        grafico_cotovelo(metricas),
        grafico_silhueta_por_k(metricas),
        grafico_diagrama_silhueta(perfil),
        grafico_variancia_pca(metricas),
        grafico_clusters_pca(metricas, perfil, "kmeans"),
        grafico_clusters_pca(metricas, perfil, "hdbscan"),
        grafico_filtro_hdbscan(metricas),
        metricas.get("comparacao_espaco", ""),
        tabela_comparacao(metricas),
    )
