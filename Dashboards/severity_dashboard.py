"""Dashboard de gravidade, hospitalização e desfechos."""

if __package__:
    from .tratamento_dados import carregar_dados_tratados
else:
    from tratamento_dados import carregar_dados_tratados

import dash
import pandas as pd
import plotly.express as px
from dash import Input, Output, dcc, html


COMORBIDITIES = {
    "Hipertensão": "hipertensao",
    "Diabetes": "diabetes",
    "Doença Renal": "renal",
    "Hematológica": "hematologia",
    "Hepatopatia": "hepatopatia",
    "Autoimune": "autoimune",
}
SEVERITY_LABELS = {
    "sinais_alarme": "Sinais de Alarme",
    "caso_grave": "Casos Graves",
    "obito": "Óbitos",
}
SEVERITY_COLORS = {
    "Sinais de Alarme": "#e08f04",
    "Casos Graves": "#dc2626",
    "Óbitos": "#000000",
}


class DashboardGravidade:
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

    def __init__(self) -> None:
        self.df = carregar_dados_tratados()
        self.app = dash.Dash(__name__)
        self.app.title = "Gravidade, Hospitalização e Desfechos"
        self.app.layout = self._criar_layout()
        self._registrar_callbacks()

    @staticmethod
    def _options(values):
        return [{"label": str(value), "value": value} for value in values]

    def _criar_layout(self):
        filtros = [
            ("Ano:", "filtro-ano", "ano", "Selecione o(s) ano(s)"),
            ("Doença:", "filtro-doenca", "doenca", "Selecione a(s) doença(s)"),
            ("Município:", "filtro-municipio", "municipio", "Selecione o(s) município(s)"),
        ]
        cards = [
            ("Taxa de Hospitalização", "card-taxa-hosp"),
            ("Casos de Alarme / Graves", "card-casos-graves"),
            ("Óbitos Confirmados", "card-obitos"),
            ("Tempo Médio Encerramento", "card-tempo-medio"),
        ]
        return html.Div(
            [
                html.Div([
                    html.H1("Gravidade, Hospitalização e Desfechos",
                            style={"color": "#1e293b", "marginBottom": "5px"}),
                    html.H4("Quais doenças ou grupos apresentam maior gravidade?",
                            style={"color": "#64748b", "fontWeight": "normal", "marginTop": "0px"}),
                ], style={"marginBottom": "20px"}),
                html.Div([
                    html.H5("🔍 Filtros de Análise",
                            style={"marginBottom": "12px", "color": "#334155"}),
                    html.Div([
                        html.Div([
                            html.Label(label, style={"fontWeight": "bold", "color": "#475569"}),
                            dcc.Dropdown(
                                id=identifier,
                                options=self._options(sorted(self.df[column].unique())),
                                value=sorted(self.df[column].unique()),
                                multi=True,
                                placeholder=placeholder,
                            ),
                        ], style={"flex": "1", "minWidth": "200px"})
                        for label, identifier, column, placeholder in filtros
                    ], style={"display": "flex", "gap": "20px", "flexWrap": "wrap"}),
                ], style={
                    "backgroundColor": "#ffffff", "borderRadius": "10px", "padding": "15px",
                    "boxShadow": "0 2px 8px rgba(0,0,0,0.08)", "marginBottom": "20px",
                }),
                html.Div([
                    html.Div([
                        html.P(label, style={"color": "#64748b", "fontSize": "14px", "margin": "0"}),
                        html.H2(id=identifier, style={"color": "#000000", "margin": "8px 0 0 0"}),
                    ], style=self.CARD_STYLE)
                    for label, identifier in cards
                ], style={"display": "flex", "justifyContent": "space-between",
                          "flexWrap": "wrap", "margin": "-8px"}),
                html.Br(),
                html.Div([
                    html.Div(dcc.Graph(id=graph), style=self.GRAPH_STYLE)
                    for graph in ("grafico-comorbidades", "grafico-gravidade-doenca")
                ], style={"display": "flex", "gap": "20px", "flexWrap": "wrap"}),
            ],
            style={"backgroundColor": "#f4f6f9", "fontFamily": "Segoe UI, sans-serif",
                   "padding": "25px"},
        )

    def _filtrar_registros(self, anos, doencas, municipios) -> pd.DataFrame:
        return self.df[
            self.df["ano"].isin(anos)
            & self.df["doenca"].isin(doencas)
            & self.df["municipio"].isin(municipios)
        ]

    @staticmethod
    def _formatar_contagem(valor, ausente):
        return f"{valor:,}".replace(",", ".") if pd.notna(valor) else ausente

    def _calcular_indicadores(self, dados: pd.DataFrame) -> tuple:
        confirmados_hosp = dados["hospitalizado"]
        graves = (dados["sinais_alarme"] | dados["caso_grave"]).sum(min_count=1)
        obitos = dados["obito"].sum(min_count=1)
        tempo = dados["tempo_encerramento"].dropna().mean()
        return (
            f"{confirmados_hosp.mean() * 100:.1f}%"
            if pd.notna(confirmados_hosp.mean()) else "Não informado",
            self._formatar_contagem(graves, "Não disponível"),
            self._formatar_contagem(obitos, "Não informado"),
            f"{tempo:.0f} dias" if pd.notna(tempo) else "N/A",
        )

    def _grafico_comorbidades(self, dados: pd.DataFrame):
        taxas = []
        for label, column in COMORBIDITIES.items():
            grupo = dados[dados[column] == 1]
            taxa = grupo["hospitalizado"].mean() * 100
            taxas.append({
                "Comorbidade": label,
                "Taxa Hospitalização (%)": round(float(taxa), 1) if pd.notna(taxa) else float("nan"),
                "Respostas conhecidas": int(grupo["hospitalizado"].count()),
            })

        figura = px.bar(
            pd.DataFrame(taxas), x="Taxa Hospitalização (%)", y="Comorbidade",
            orientation="h", text="Taxa Hospitalização (%)",
            title="<b>Taxa de Hospitalização por Comorbidade</b>",
            labels={"Taxa Hospitalização (%)": "Taxa de Hospitalização (%)",
                    "Comorbidade": "Comorbidade"},
            color="Taxa Hospitalização (%)", color_continuous_scale="Reds",
        )
        figura.update_layout(
            template="plotly_white", margin=dict(l=20, r=20, t=50, b=20),
            coloraxis_showscale=False,
        )
        return figura

    def _grafico_gravidade(self, dados: pd.DataFrame):
        gravidade = dados.groupby("doenca")[list(SEVERITY_LABELS)].sum(
            min_count=1).reset_index()
        gravidade = gravidade.melt(
            id_vars="doenca", value_vars=list(SEVERITY_LABELS),
            var_name="Classificação", value_name="Casos",
        )
        gravidade["Classificação"] = gravidade["Classificação"].map(SEVERITY_LABELS)
        figura = px.bar(
            gravidade, x="doenca", y="Casos", color="Classificação", barmode="group",
            title="<b>Complicações e Gravidade Clínica por Doença</b>",
            labels={"doenca": "Doença", "Casos": "Total de Casos", "Classificação": "Tipo"},
            color_discrete_map=SEVERITY_COLORS,
        )
        figura.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=50, b=20))
        return figura

    def _resultado_vazio(self, titulo: str):
        figura = px.bar(title=titulo)
        return "0%", "0", "0", "-", figura, figura

    def atualizar_dashboard(self, anos, doencas, municipios):
        if not anos or not doencas or not municipios:
            return self._resultado_vazio(
                "Selecione opções nos filtros para visualizar a análise.")
        dados = self._filtrar_registros(anos, doencas, municipios)
        if dados.empty:
            return self._resultado_vazio("Nenhum registro encontrado com os filtros aplicados.")
        return (
            *self._calcular_indicadores(dados),
            self._grafico_comorbidades(dados),
            self._grafico_gravidade(dados),
        )

    def _registrar_callbacks(self) -> None:
        @self.app.callback(
            Output("card-taxa-hosp", "children"), Output("card-casos-graves", "children"),
            Output("card-obitos", "children"), Output("card-tempo-medio", "children"),
            Output("grafico-comorbidades", "figure"),
            Output("grafico-gravidade-doenca", "figure"),
            Input("filtro-ano", "value"), Input("filtro-doenca", "value"),
            Input("filtro-municipio", "value"),
        )
        def atualizar_callback(anos, doencas, municipios):
            return self.atualizar_dashboard(anos, doencas, municipios)


dashboard_gravidade = DashboardGravidade()
app = dashboard_gravidade.app


def atualizar_dashboard(anos, doencas, municipios):
    return dashboard_gravidade.atualizar_dashboard(anos, doencas, municipios)


if __name__ == "__main__":
    app.run(debug=False, port=8053)
