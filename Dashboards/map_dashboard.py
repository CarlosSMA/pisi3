"""Dashboard epidemiológico e de priorização territorial."""

if __package__:
    from .tratamento_dados import (
        carregar_dados_tratados,
        normalizar_bairro,
        substituir_nao_informado_pela_moda,
    )
else:
    from tratamento_dados import (
        carregar_dados_tratados,
        normalizar_bairro,
        substituir_nao_informado_pela_moda,
    )

import json
import logging
import urllib.request
from urllib.error import URLError

import dash
import pandas as pd
import plotly.express as px
from dash import Input, Output, dcc, html


CARD_STYLE = {
    "backgroundColor": "#ffffff", "borderRadius": "10px", "padding": "18px",
    "boxShadow": "0 2px 8px rgba(0,0,0,0.08)", "textAlign": "center",
    "flex": "1", "margin": "8px",
}
GRAPH_STYLE = {
    "flex": "1", "minWidth": "450px", "backgroundColor": "#ffffff",
    "padding": "15px", "borderRadius": "10px",
    "boxShadow": "0 2px 8px rgba(0,0,0,0.08)",
}
KPI_LABELS = [
    ("Total de Bairros Notificados", "card-total-bairros"),
    ("Bairro / Ponto de Pico", "card-bairro-pico"),
    ("Casos na Localidade Líder", "card-casos-bairro-pico"),
    ("Média de Casos por Ponto", "card-media-bairro"),
]
TERRITORIAL_VIEWS = {
    "Bairro de Residência": ("bairro", "Bairro"),
    "Município de Notificação": ("mun_notificacao", "Município de Notificação"),
    "Unidade de Saúde": ("unidade_saude", "Unidade de Saúde"),
}
MAP_URL = "https://raw.githubusercontent.com/gvanrossum/geojson-recife/master/bairros.json"


def carregar_geojson_recife():
    try:
        with urllib.request.urlopen(MAP_URL, timeout=10) as response:
            geojson = json.loads(response.read().decode())
        for feature in geojson["features"]:
            feature["properties"]["nome_normalizado"] = normalizar_bairro(
                feature["properties"].get("name")
            )
        return geojson
    except (TimeoutError, URLError) as error:
        logging.getLogger(__name__).warning(
            "Não foi possível carregar o GeoJSON do Recife; o painel usará o gráfico alternativo: %s",
            error,
        )
        return None


class DashboardGeoespacial:
    FILTER_STYLE = {
        "backgroundColor": "#ffffff", "borderRadius": "10px", "padding": "15px",
        "boxShadow": "0 2px 8px rgba(0,0,0,0.08)", "marginBottom": "20px",
    }

    def __init__(self) -> None:
        self.df = carregar_dados_tratados()
        self.geojson = carregar_geojson_recife()
        self.app = dash.Dash(__name__)
        self.app.title = "Mapa Epidemiológico e Priorização Territorial"
        self.app.layout = self._criar_layout()
        self._registrar_callbacks()

    @staticmethod
    def _options(values):
        return [{"label": str(value), "value": value} for value in values]

    def _dropdown(self, identifier, label, values, multi=True, default=None):
        value = default if default is not None else (values if multi else (values[0] if values else None))
        return html.Div([
            html.Label(label, style={"fontWeight": "bold", "color": "#475569"}),
            dcc.Dropdown(
                id=identifier, options=self._options(values), value=value, multi=multi,
                placeholder=f"Selecione {label.lower()}",
            ),
        ], style={"flex": "1", "minWidth": "200px"})

    def _criar_layout(self):
        anos = sorted(self.df["ano"].unique())
        doencas = sorted(self.df["doenca"].unique())
        municipios = sorted(str(value) for value in self.df["mun_residencia"].dropna().unique())
        return html.Div([
            html.Div([
                html.H1("🗺️ Mapa Epidemiológico e Priorização Territorial",
                        style={"color": "#1e293b", "marginBottom": "5px"}),
                html.H4("Pergunta Principal: Quais bairros apresentam maior concentração de risco e casos?",
                        style={"color": "#64748b", "fontWeight": "normal", "marginTop": "0"}),
            ], style={"marginBottom": "20px"}),
            html.Div([
                html.H5("🔍 Filtros de Análise Territorial e Origem da Informação",
                        style={"marginBottom": "12px", "color": "#334155"}),
                html.Div([
                    self._dropdown("filtro-perspectiva", "Visão Territorial:", [
                        "Bairro de Residência", "Município de Notificação", "Unidade de Saúde",
                    ], multi=False, default="Bairro de Residência"),
                    self._dropdown("filtro-ano", "Ano:", anos),
                    self._dropdown("filtro-doenca", "Doença:", doencas),
                    self._dropdown("filtro-municipio", "Município de Residência:", municipios),
                ], style={"display": "flex", "gap": "20px", "flexWrap": "wrap",
                          "marginBottom": "10px"}),
            ], style=self.FILTER_STYLE),
            html.Div([
                html.Div([
                    html.P(label, style={"color": "#64748b", "fontSize": "14px", "margin": "0"}),
                    html.H2(id=identifier, style={"color": "#000000", "margin": "8px 0 0 0"}),
                ], style=CARD_STYLE)
                for label, identifier in KPI_LABELS
            ], style={"display": "flex", "justifyContent": "space-between",
                      "flexWrap": "wrap", "margin": "-8px"}),
            html.Br(),
            html.Div([
                html.Div(dcc.Graph(id=identifier), style=GRAPH_STYLE)
                for identifier in ("mapa-real-bairros", "grafico-ranking-bairros")
            ], style={"display": "flex", "gap": "20px", "flexWrap": "wrap"}),
        ], style={"backgroundColor": "#f4f6f9", "fontFamily": "Segoe UI, sans-serif",
                  "padding": "25px"})

    def _filtrar_registros(self, anos, doencas, municipios) -> pd.DataFrame:
        return self.df[
            self.df["ano"].isin(anos)
            & self.df["doenca"].isin(doencas)
            & self.df["mun_residencia"].isin(municipios)
        ]

    def _calcular_indicadores(self, dados: pd.DataFrame, coluna: str):
        counts = dados.groupby(coluna)["casos"].sum().reset_index().sort_values(
            by="casos", ascending=False)
        total_locais = len(counts)
        return (
            counts,
            total_locais,
            counts.iloc[0][coluna],
            counts.iloc[0]["casos"],
            dados["casos"].sum() / total_locais if total_locais else 0,
        )

    def _criar_figura_mapa(self, counts, perspectiva, coluna, label):
        nomes_mapa = {
            feature["properties"].get("nome_normalizado")
            for feature in (self.geojson or {}).get("features", [])
        }
        usar_mapa = perspectiva == "Bairro de Residência" and counts[coluna].isin(nomes_mapa).any()
        if usar_mapa:
            figura = px.choropleth_map(
                counts, geojson=self.geojson, locations="bairro",
                featureidkey="properties.nome_normalizado", color="casos",
                color_continuous_scale="Reds", map_style="carto-positron", zoom=10.5,
                center={"lat": -8.0476, "lon": -34.8770}, opacity=0.7,
                title="<b>Mapa Real por Bairros do Recife (Intensidade de Casos)</b>",
                labels={"casos": "Total de Casos", "bairro": "Bairro"},
            )
        else:
            figura = px.bar(
                counts.head(10), x="casos", y=coluna, orientation="h",
                title=f"<b>Distribuição de Casos por {label}</b>", color="casos",
                color_continuous_scale="Reds",
                labels={"casos": "Total de Casos", "bairro": "Bairro", coluna: label},
            )
        figura.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=50, b=20))
        return figura

    @staticmethod
    def _criar_figura_ranking(counts, coluna, label):
        top = counts.head(15).sort_values(by="casos", ascending=True)
        figura = px.bar(
            top, x="casos", y=coluna, orientation="h", text="casos",
            title=f"<b>Ranking Top 15 - {label} (Prioridade de Campo)</b>",
            labels={"casos": "Total de Casos Notificados", coluna: label},
            color="casos", color_continuous_scale="Reds",
        )
        figura.update_layout(
            template="plotly_white", margin=dict(l=20, r=20, t=50, b=20),
            coloraxis_showscale=False,
        )
        return figura

    def _resultado_vazio(self, titulo):
        figura = px.bar(title=titulo)
        return "0", "-", "0", "0", figura, figura

    def atualizar_dashboard(self, perspectiva, anos, doencas, municipios):
        if not perspectiva or not anos or not doencas or not municipios:
            return self._resultado_vazio("Selecione opções nos filtros para visualizar a análise.")
        dados = self._filtrar_registros(anos, doencas, municipios)
        coluna, label = TERRITORIAL_VIEWS.get(
            perspectiva, ("unidade_saude", "Unidade de Saúde"))
        dados = substituir_nao_informado_pela_moda(dados, [coluna])
        if dados.empty:
            return self._resultado_vazio(
                f"Nenhum registro de {label.lower()} encontrado com os filtros aplicados.")
        counts, locais, pico, casos_pico, media = self._calcular_indicadores(dados, coluna)
        return (
            f"{locais:,}".replace(",", "."), str(pico),
            f"{casos_pico:,}".replace(",", "."), f"{media:.1f}",
            self._criar_figura_mapa(counts, perspectiva, coluna, label),
            self._criar_figura_ranking(counts, coluna, label),
        )

    def _registrar_callbacks(self) -> None:
        @self.app.callback(
            Output("card-total-bairros", "children"), Output("card-bairro-pico", "children"),
            Output("card-casos-bairro-pico", "children"), Output("card-media-bairro", "children"),
            Output("mapa-real-bairros", "figure"), Output("grafico-ranking-bairros", "figure"),
            Input("filtro-perspectiva", "value"), Input("filtro-ano", "value"),
            Input("filtro-doenca", "value"), Input("filtro-municipio", "value"),
        )
        def atualizar_callback(visao, anos, doencas, municipios):
            return self.atualizar_dashboard(visao, anos, doencas, municipios)


dashboard_geoespacial = DashboardGeoespacial()
app = dashboard_geoespacial.app
geojson_bairros = dashboard_geoespacial.geojson


def criar_dropdown(id_elem, rotulo, lista, multi=True, valor_padrao=None):
    return dashboard_geoespacial._dropdown(id_elem, rotulo, lista, multi, valor_padrao)


def atualizar_dashboard(perspectiva, sel_anos, sel_doencas, sel_muns):
    return dashboard_geoespacial.atualizar_dashboard(
        perspectiva, sel_anos, sel_doencas, sel_muns)


if __name__ == "__main__":
    app.run(debug=False, port=8053)
