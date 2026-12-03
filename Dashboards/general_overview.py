"""Dashboard do panorama geral das arboviroses."""

if __package__:
    from .tratamento_dados import carregar_dados_tratados
else:
    from tratamento_dados import carregar_dados_tratados

import dash
from dash import dcc, html, Input, Output
import pandas as pd
import plotly.express as px


class PanoramaGeralDashboard:
    def __init__(self) -> None:
        self.df = carregar_dados_tratados()
        self.app = dash.Dash(__name__)
        self.app.title = "Panorama Geral das Arboviroses"
        self.card_style = self._criar_estilo_card()
        self.filter_style = self._criar_estilo_filtro()
        self.app.layout = self.criar_layout()
        self._registrar_callbacks()

    def _criar_estilo_card(self) -> dict:
        return {
            "backgroundColor": "#ffffff",
            "borderRadius": "10px",
            "padding": "18px",
            "boxShadow": "0 2px 8px rgba(0,0,0,0.08)",
            "textAlign": "center",
            "flex": "1",
            "margin": "8px",
        }

    def _criar_estilo_filtro(self) -> dict:
        return {
            "backgroundColor": "#ffffff",
            "borderRadius": "10px",
            "padding": "15px",
            "boxShadow": "0 2px 8px rgba(0,0,0,0.08)",
            "marginBottom": "20px",
        }

    def _criar_opcoes(self, coluna: str) -> list[dict]:
        return [
            {"label": str(valor), "value": valor}
            for valor in sorted(self.df[coluna].unique())
        ]

    def _criar_filtro(self, rotulo: str, id_filtro: str, opcoes: list[dict]):
        return html.Div(
            style={"flex": "1", "minWidth": "200px"},
            children=[
                html.Label(
                    rotulo,
                    style={"fontWeight": "bold", "color": "#475569"},
                ),
                dcc.Dropdown(
                    id=id_filtro,
                    options=opcoes,
                    value=[opcao["value"] for opcao in opcoes],
                    multi=True,
                    placeholder=f"Selecione {rotulo.lower().replace(':', '')}",
                ),
            ],
        )

    def criar_layout(self):
        opcoes_anos = self._criar_opcoes("ano")
        opcoes_doencas = self._criar_opcoes("doenca")
        opcoes_municipios = self._criar_opcoes("municipio")

        return html.Div(
            style={
                "backgroundColor": "#f4f6f9",
                "fontFamily": "Segoe UI, sans-serif",
                "padding": "25px",
            },
            children=[
                html.Div(
                    children=[
                        html.H1(
                            "Panorama Geral das Arboviroses",
                            style={"color": "#1e293b", "marginBottom": "5px"},
                        ),
                        html.H4(
                            "Pergunta Principal: Como os casos evoluíram ao longo do período?",
                            style={
                                "color": "#64748b",
                                "fontWeight": "normal",
                                "marginTop": "0px",
                            },
                        ),
                    ],
                    style={"marginBottom": "20px"},
                ),
                html.Div(
                    style=self.filter_style,
                    children=[
                        html.H5(
                            "Filtros de Análise",
                            style={"marginBottom": "12px", "color": "#334155"},
                        ),
                        html.Div(
                            style={"display": "flex", "gap": "20px", "flexWrap": "wrap"},
                            children=[
                                self._criar_filtro("Ano:", "filtro-ano", opcoes_anos),
                                self._criar_filtro("Doença:", "filtro-doenca", opcoes_doencas),
                                self._criar_filtro(
                                    "Município:",
                                    "filtro-municipio",
                                    opcoes_municipios,
                                ),
                            ],
                        ),
                    ],
                ),
                html.Div(
                    style={
                        "display": "flex",
                        "justifyContent": "space-between",
                        "flexWrap": "wrap",
                        "margin": "-8px",
                    },
                    children=[
                        self._criar_card("Total de Casos", "card-total-casos"),
                        self._criar_card(
                            "Doença Predominante",
                            "card-doenca-predominante",
                        ),
                        self._criar_card("Ano de Maior Ocorrência", "card-ano-pico"),
                        self._criar_card(
                            "Semana Epidemiológica de Pico",
                            "card-semana-pico",
                        ),
                    ],
                ),
                html.Br(),
                html.Div(
                    style={"display": "flex", "gap": "20px", "flexWrap": "wrap"},
                    children=[
                        self._criar_painel_grafico("grafico-linha-semana"),
                        self._criar_painel_grafico("grafico-barra-ano"),
                    ],
                ),
            ],
        )

    def _criar_card(self, titulo: str, id_card: str):
        return html.Div(
            style=self.card_style,
            children=[
                html.P(
                    titulo,
                    style={
                        "color": "#64748b",
                        "fontSize": "14px",
                        "margin": "0",
                    },
                ),
                html.H2(
                    id=id_card,
                    style={"color": "#0f172a", "margin": "8px 0 0 0"},
                ),
            ],
        )

    def _criar_painel_grafico(self, id_grafico: str):
        return html.Div(
            style={
                "flex": "1",
                "minWidth": "450px",
                "backgroundColor": "#ffffff",
                "padding": "15px",
                "borderRadius": "10px",
                "boxShadow": "0 2px 8px rgba(0,0,0,0.08)",
            },
            children=[dcc.Graph(id=id_grafico)],
        )

    def _registrar_callbacks(self) -> None:
        @self.app.callback(
            [
                Output("card-total-casos", "children"),
                Output("card-doenca-predominante", "children"),
                Output("card-ano-pico", "children"),
                Output("card-semana-pico", "children"),
                Output("grafico-linha-semana", "figure"),
                Output("grafico-barra-ano", "figure"),
            ],
            [
                Input("filtro-ano", "value"),
                Input("filtro-doenca", "value"),
                Input("filtro-municipio", "value"),
            ],
        )
        def atualizar_dashboard(anos, doencas, municipios):
            return self.atualizar_dashboard(anos, doencas, municipios)

    def _criar_figure_vazia(self, titulo: str):
        return px.line(title=titulo)

    def _resultado_sem_selecao(self):
        figura = self._criar_figure_vazia(
            "Selecione opções nos filtros para visualizar a análise."
        )
        return "0", "-", "-", "-", figura, figura

    def _resultado_sem_registros(self):
        figura = self._criar_figure_vazia(
            "Nenhum registro encontrado com os filtros aplicados."
        )
        return "0", "-", "-", "-", figura, figura

    def _filtrar_dados(self, anos, doencas, municipios) -> pd.DataFrame:
        return self.df[
            self.df["ano"].isin(anos)
            & self.df["doenca"].isin(doencas)
            & self.df["municipio"].isin(municipios)
        ]

    def _calcular_kpis(self, dados: pd.DataFrame) -> tuple:
        total_casos = dados["casos"].sum()
        doenca_predominante = dados.groupby("doenca")["casos"].sum().idxmax()
        ano_pico = dados.groupby("ano")["casos"].sum().idxmax()
        contagem_semanal = dados.groupby("semana_epidemiologica")["casos"].sum()
        semana_pico = (
            int(contagem_semanal.idxmax())
            if not contagem_semanal.empty
            else None
        )
        return total_casos, doenca_predominante, ano_pico, semana_pico

    def _criar_figura_linha(
        self,
        dados: pd.DataFrame,
        doencas,
    ):
        serie = dados.dropna(subset=["inicio_semana_notificacao"])
        df_semana = serie.groupby(
            ["inicio_semana_notificacao", "doenca"]
        )["casos"].sum().reset_index()

        if not df_semana.empty:
            semanas = pd.date_range(
                df_semana["inicio_semana_notificacao"].min(),
                df_semana["inicio_semana_notificacao"].max(),
                freq="W-SUN",
            )
            grade = pd.MultiIndex.from_product(
                [semanas, doencas],
                names=["inicio_semana_notificacao", "doenca"],
            )
            df_semana = (
                df_semana.set_index(
                    ["inicio_semana_notificacao", "doenca"]
                )
                .reindex(grade)
                .reset_index()
            )

        figura = px.line(
            df_semana,
            x="inicio_semana_notificacao",
            y="casos",
            color="doenca",
            markers=True,
            title="<b>Evolução Semanal dos Casos por Doença</b>",
            labels={
                "inicio_semana_notificacao": "Início da semana de notificação",
                "casos": "Total de Casos",
                "doenca": "Doença",
            },
            color_discrete_map={
                "Dengue": "#cd73b8",
                "Chikungunya": "#9648BA",
                "Zika": "#b96433",
            },
        )
        figura.update_layout(
            template="plotly_white",
            margin=dict(l=20, r=20, t=50, b=20),
            xaxis=dict(type="date"),
        )
        return figura

    def _criar_figura_barras(self, dados: pd.DataFrame):
        df_ano = dados.groupby(["ano", "doenca"])["casos"].sum().reset_index()
        figura = px.bar(
            df_ano,
            x="ano",
            y="casos",
            color="doenca",
            barmode="group",
            title="<b>Comparativo Anual por Doença</b>",
            labels={"ano": "Ano", "casos": "Total de Casos", "doenca": "Doença"},
            color_discrete_map={
                "Dengue": "#cd73b8",
                "Chikungunya": "#9648BA",
                "Zika": "#b96433",
            },
        )
        figura.update_layout(
            template="plotly_white",
            margin=dict(l=20, r=20, t=50, b=20),
            xaxis=dict(type="category"),
        )
        return figura

    def _formatar_total(self, total_casos) -> str:
        return f"{total_casos:,}".replace(",", ".")

    def atualizar_dashboard(self, anos, doencas, municipios):
        if not anos or not doencas or not municipios:
            return self._resultado_sem_selecao()

        dados = self._filtrar_dados(anos, doencas, municipios)
        if dados.empty:
            return self._resultado_sem_registros()

        total, doenca, ano, semana = self._calcular_kpis(dados)
        figura_linha = self._criar_figura_linha(dados, doencas)
        figura_barras = self._criar_figura_barras(dados)

        return (
            self._formatar_total(total),
            str(doenca),
            str(ano),
            f"Semana {semana}" if semana is not None else "Não informado",
            figura_linha,
            figura_barras,
        )


panorama_geral = PanoramaGeralDashboard()
app = panorama_geral.app


def atualizar_dashboard(anos, doencas, municipios):
    return panorama_geral.atualizar_dashboard(anos, doencas, municipios)


if __name__ == "__main__":
    app.run(debug=False, port=8050)
