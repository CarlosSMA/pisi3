import dash
from dash import Input, Output, dcc, html

if __package__:
    from . import classificacao_dashboard
    from . import clinical_dashboard
    from . import clustering_dashboard
    from . import demographic_dashboard
    from . import fairness_dashboard
    from . import general_overview
    from . import map_dashboard
    from . import severity_dashboard
else:
    import classificacao_dashboard
    import clinical_dashboard
    import clustering_dashboard
    import demographic_dashboard
    import fairness_dashboard
    import general_overview
    import map_dashboard
    import severity_dashboard


app = dash.Dash(__name__, suppress_callback_exceptions=True)
app.title = "VetorRisco - Dashboards"

TAB_STYLE = {
    "padding": "14px 20px",
    "fontWeight": "600",
    "color": "#475569",
    "border": "none",
}
TAB_SELECTED_STYLE = {
    **TAB_STYLE,
    "color": "#2563eb",
    "borderBottom": "3px solid #2563eb",
}

app.layout = html.Div(
    style={
        "backgroundColor": "#f4f6f9",
        "fontFamily": "Segoe UI, sans-serif",
        "minHeight": "100vh",
    },
    children=[
        html.Div(
            style={
                "backgroundColor": "#0f172a",
                "color": "#ffffff",
                "padding": "20px 30px",
            },
            children=[
                html.H1("VetorRisco", style={"margin": "0", "fontSize": "28px"}),
                html.P(
                    "Monitorização interativa das arboviroses",
                    style={"margin": "5px 0 0", "color": "#cbd5e1"},
                ),
            ],
        ),
        dcc.Tabs(
            id="dashboard-tabs",
            value="tab-geral",
            parent_style={
                "backgroundColor": "#ffffff",
                "padding": "0 25px",
                "boxShadow": "0 2px 8px rgba(15, 23, 42, .08)",
            },
            children=[
                dcc.Tab(
                    label="Panorama geral",
                    value="tab-geral",
                    style=TAB_STYLE,
                    selected_style=TAB_SELECTED_STYLE,
                ),
                dcc.Tab(
                    label="Clínico",
                    value="tab-clinico",
                    style=TAB_STYLE,
                    selected_style=TAB_SELECTED_STYLE,
                ),
                dcc.Tab(
                    label="Gravidade",
                    value="tab-gravidade",
                    style=TAB_STYLE,
                    selected_style=TAB_SELECTED_STYLE,
                ),
                dcc.Tab(
                    label="Demográfico",
                    value="tab-demografico",
                    style=TAB_STYLE,
                    selected_style=TAB_SELECTED_STYLE,
                ),
                dcc.Tab(
                    label="Geoespacial",
                    value="tab-geoespacial",
                    style=TAB_STYLE,
                    selected_style=TAB_SELECTED_STYLE,
                ),
                dcc.Tab(
                    label="Justiça operacional",
                    value="tab-justica",
                    style=TAB_STYLE,
                    selected_style=TAB_SELECTED_STYLE,
                ),
                dcc.Tab(
                    label="Clusterização",
                    value="tab-clusterizacao",
                    style=TAB_STYLE,
                    selected_style=TAB_SELECTED_STYLE,
                ),
                dcc.Tab(
                    label="Classificação",
                    value="tab-classificacao",
                    style=TAB_STYLE,
                    selected_style=TAB_SELECTED_STYLE,
                ),
            ],
        ),
        html.Div(id="dashboard-content", style={"padding": "25px"}),
    ],
)


@app.callback(
    Output("dashboard-content", "children"),
    Input("dashboard-tabs", "value"),
)
def render_dashboard(tab):
    dashboards = {
        "tab-geral": general_overview.app.layout,
        "tab-clinico": clinical_dashboard.app.layout,
        "tab-gravidade": severity_dashboard.app.layout,
        "tab-demografico": demographic_dashboard.app.layout,
        "tab-geoespacial": map_dashboard.app.layout,
        "tab-justica": fairness_dashboard.app.layout,
        "tab-clusterizacao": clustering_dashboard.app.layout,
        "tab-classificacao": classificacao_dashboard.app.layout,
    }
    return dashboards[tab]


@app.callback(
    Output("card-total-casos", "children"),
    Output("card-doenca-predominante", "children"),
    Output("card-ano-pico", "children"),
    Output("card-semana-pico", "children"),
    Output("grafico-linha-semana", "figure"),
    Output("grafico-barra-ano", "figure"),
    Input("filtro-ano", "value"),
    Input("filtro-doenca", "value"),
    Input("filtro-municipio", "value"),
)
def update_general(anos, doencas, municipios):
    return general_overview.panorama_geral.atualizar_dashboard(
        anos,
        doencas,
        municipios,
    )


@app.callback(
    Output("kpi-total", "children"),
    Output("kpi-confirmados", "children"),
    Output("kpi-laboratorio", "children"),
    Output("kpi-notificacao", "children"),
    Output("kpi-encerramento", "children"),
    Output("grafico-sintomas", "figure"),
    Output("grafico-sintomas-caracteristicos", "figure"),
    Output("grafico-criterio", "figure"),
    Output("grafico-classificacao", "figure"),
    Output("grafico-exames", "figure"),
    Output("grafico-sorotipo", "figure"),
    Output("grafico-intervalos", "figure"),
    Output("grafico-intervalos-ano", "figure"),
    Output("tabela", "data"),
    Output("tabela", "columns"),
    Input("filtro-ano", "value"),
    Input("filtro-doenca", "value"),
    Input("filtro-situacao", "value"),
    Input("filtro-semana", "value"),
)
def update_clinical(selected_years, selected_diseases, selected_statuses, week_range):
    return clinical_dashboard.dashboard_clinico.atualizar_dashboard(
        selected_years, selected_diseases, selected_statuses, week_range
    )


@app.callback(
    Output("card-taxa-hosp", "children"),
    Output("card-casos-graves", "children"),
    Output("card-obitos", "children"),
    Output("card-tempo-medio", "children"),
    Output("grafico-comorbidades", "figure"),
    Output("grafico-gravidade-doenca", "figure"),
    Input("filtro-ano", "value"),
    Input("filtro-doenca", "value"),
    Input("filtro-municipio", "value"),
)
def update_severity(anos, doencas, municipios):
    return severity_dashboard.dashboard_gravidade.atualizar_dashboard(
        anos, doencas, municipios
    )


@app.callback(
    Output("total", "children"),
    Output("idade", "children"),
    Output("sexo", "children"),
    Output("raca", "children"),
    Output("grafico-idade", "figure"),
    Output("grafico-sexo", "figure"),
    Output("grafico-raca", "figure"),
    Output("grafico-ano", "figure"),
    Input("filtro-ano", "value"),
    Input("filtro-doenca", "value"),
    Input("filtro-municipio", "value"),
)
def update_demographic(selected_years, selected_diseases, selected_municipalities):
    return demographic_dashboard.dashboard_demografico.atualizar_dashboard(
        selected_years, selected_diseases, selected_municipalities
    )


@app.callback(
    Output("card-total-bairros", "children"),
    Output("card-bairro-pico", "children"),
    Output("card-casos-bairro-pico", "children"),
    Output("card-media-bairro", "children"),
    Output("mapa-real-bairros", "figure"),
    Output("grafico-ranking-bairros", "figure"),
    Input("filtro-perspectiva", "value"),
    Input("filtro-ano", "value"),
    Input("filtro-doenca", "value"),
    Input("filtro-municipio", "value"),
)
def update_map(perspectiva, anos, doencas, municipios):
    return map_dashboard.dashboard_geoespacial.atualizar_dashboard(
        perspectiva, anos, doencas, municipios
    )


@app.callback(
    Output("justica-aviso", "children"),
    Output("justica-mae", "children"),
    Output("justica-diferenca-unidade", "children"),
    Output("justica-diferenca-doenca", "children"),
    Output("grafico-mae-unidades", "figure"),
    Output("grafico-mae-doencas", "figure"),
    Output("tabela-unidades", "data"),
    Output("tabela-doencas", "data"),
    Input("dashboard-tabs", "value"),
)
def update_fairness(tab):
    return fairness_dashboard.atualizar_dashboard()


@app.callback(
    Output("cluster-aviso", "children"),
    Output("cluster-kpis", "children"),
    Output("grafico-cotovelo", "figure"),
    Output("grafico-silhueta-k", "figure"),
    Output("grafico-silhueta-unidades", "figure"),
    Output("grafico-variancia-pca", "figure"),
    Output("grafico-clusters-kmeans", "figure"),
    Output("grafico-clusters-hdbscan", "figure"),
    Output("grafico-filtro-hdbscan", "figure"),
    Output("cluster-comparacao-nota", "children"),
    Output("tabela-comparacao-clusters", "data"),
    Input("dashboard-tabs", "value"),
)
def update_clustering(tab):
    return clustering_dashboard.atualizar_dashboard()


@app.callback(
    Output("classif-aviso", "children"),
    Output("classif-kpis", "children"),
    Output("grafico-classif-comparacao", "figure"),
    Output("grafico-classif-roc", "figure"),
    Output("grafico-classif-confusao", "figure"),
    Output("grafico-classif-importancia", "figure"),
    Output("tabela-comparacao-classificacao", "data"),
    Input("dashboard-tabs", "value"),
)
def update_classification(tab):
    return classificacao_dashboard.atualizar_dashboard()


if __name__ == "__main__":
    app.run(debug=False, port=8050)