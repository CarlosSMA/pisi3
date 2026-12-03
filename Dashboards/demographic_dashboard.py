"""Dashboard de perfil demográfico das arboviroses."""

if __package__:
    from .tratamento_dados import (
        carregar_dados_tratados,
        substituir_nao_informado_pela_moda,
    )
else:
    from tratamento_dados import (
        carregar_dados_tratados,
        substituir_nao_informado_pela_moda,
    )

import dash
import pandas as pd
import plotly.express as px
from dash import Input, Output, dcc, html


DISEASE_COLORS = {"Dengue": "#cd73b8", "Chikungunya": "#9648BA", "Zika": "#b96433"}
SEX_LABELS = {"F": "Feminino", "M": "Masculino", "I": "Ignorado"}
RACE_LABELS = {"1": "Branca", "2": "Preta", "3": "Amarela", "4": "Parda", "5": "Indígena", "9": "Ignorado"}


class DashboardDemografico:
    PANEL_STYLE = {
        "flex": "1", "minWidth": "450px", "backgroundColor": "#fff",
        "padding": "15px", "borderRadius": "10px",
        "boxShadow": "0 2px 8px rgba(0,0,0,.08)",
    }

    def __init__(self) -> None:
        self.df = carregar_dados_tratados()
        self.app = dash.Dash(__name__)
        self.app.title = "Perfil demográfico das arboviroses"
        self.app.layout = self._criar_layout()
        self._registrar_callbacks()

    def _criar_layout(self):
        filtros = [
            ("Ano", "filtro-ano", self.df["ano"].unique()),
            ("Doença", "filtro-doenca", self.df["doenca"].unique()),
            ("Município", "filtro-municipio", self.df["municipio"].unique()),
        ]
        kpis = [
            ("Total de registros", "total"), ("Idade mediana", "idade"),
            ("Sexo predominante", "sexo"), ("Raça/cor predominante", "raca"),
        ]
        graficos = ["grafico-idade", "grafico-sexo", "grafico-raca", "grafico-ano"]

        return html.Div(
            [
                html.H1("Perfil demográfico das arboviroses", style={"color": "#1e293b"}),
                html.P("Análise dos registros de Dengue, Chikungunya e Zika por características demográficas."),
                html.Div(
                    [
                        html.Div(
                            [
                                html.Label(rotulo),
                                dcc.Dropdown(
                                    id=id_filtro,
                                    options=[{"label": str(v), "value": v} for v in sorted(valores)],
                                    value=sorted(valores),
                                    multi=True,
                                ),
                            ],
                            style={"flex": "1", "minWidth": "200px"},
                        )
                        for rotulo, id_filtro, valores in filtros
                    ],
                    style={
                        "display": "flex", "gap": "20px", "flexWrap": "wrap",
                        "backgroundColor": "#fff", "padding": "15px",
                        "borderRadius": "10px", "marginBottom": "20px",
                    },
                ),
                html.Div(
                    [
                        html.Div([html.P(rotulo), html.H2(id=id_kpi)], style=self.PANEL_STYLE)
                        for rotulo, id_kpi in kpis
                    ],
                    style={"display": "flex", "gap": "16px", "flexWrap": "wrap"},
                ),
                html.Br(),
                html.Div(
                    [
                        html.Div(dcc.Graph(id=id_grafico), style=self.PANEL_STYLE)
                        for id_grafico in graficos
                    ],
                    style={"display": "flex", "gap": "20px", "flexWrap": "wrap"},
                ),
            ],
            style={"backgroundColor": "#f4f6f9", "fontFamily": "Segoe UI, sans-serif", "padding": "25px"},
        )

    def _registrar_callbacks(self) -> None:
        @self.app.callback(
            Output("total", "children"), Output("idade", "children"),
            Output("sexo", "children"), Output("raca", "children"),
            Output("grafico-idade", "figure"), Output("grafico-sexo", "figure"),
            Output("grafico-raca", "figure"), Output("grafico-ano", "figure"),
            Input("filtro-ano", "value"), Input("filtro-doenca", "value"),
            Input("filtro-municipio", "value"),
        )
        def atualizar_dashboard(anos, doencas, municipios):
            return self.atualizar_dashboard(anos, doencas, municipios)

    def _resultado_vazio(self, titulo: str):
        figura = px.scatter(title=titulo)
        return "0", "—", "—", "—", figura, figura, figura, figura

    def _filtrar_registros(self, anos, doencas, municipios) -> pd.DataFrame:
        return self.df[
            self.df["ano"].isin(anos)
            & self.df["doenca"].isin(doencas)
            & self.df["municipio"].isin(municipios)
        ]

    def _criar_grafico_barras(self, dados: pd.DataFrame, coluna: str, titulo: str, rotulo: str):
        agrupado = dados.groupby([coluna, "doenca"])["casos"].sum().reset_index()
        return px.bar(
            agrupado, x=coluna, y="casos", color="doenca", barmode="group",
            title=titulo, color_discrete_map=DISEASE_COLORS,
            labels={coluna: rotulo, "casos": "Total de Casos", "doenca": "Doença"},
        )

    def _criar_grafico_idade(self, dados: pd.DataFrame):
        idade = dados.groupby("faixa_etaria", observed=False)["casos"].sum().reset_index()
        return px.bar(
            idade, x="faixa_etaria", y="casos",
            title="Distribuição por Faixa Etária",
            labels={"faixa_etaria": "Faixa Etária", "casos": "Total de Casos"},
        )

    def _preparar_dados_sexo(self, dados: pd.DataFrame) -> pd.DataFrame:
        dados_sexo = dados.copy()
        validos = ~dados_sexo["sexo"].isin(["Ignorado", "Não informado"])
        moda_sexo = dados_sexo.loc[validos, "sexo"].mode()
        if not moda_sexo.empty:
            dados_sexo.loc[~validos, "sexo"] = moda_sexo.iat[0]
        return dados_sexo

    def _criar_grafico_sexo(self, dados: pd.DataFrame):
        dados_sexo = self._preparar_dados_sexo(dados)
        return self._criar_grafico_barras(
            dados_sexo, "sexo", "Distribuição por sexo", "Sexo"
        )

    def _criar_grafico_raca(self, dados: pd.DataFrame):
        return self._criar_grafico_barras(
            dados, "raca", "Distribuição por raça/cor", "Raça/Cor"
        )

    def _criar_grafico_ano(self, dados: pd.DataFrame):
        anual = dados.groupby(["ano", "doenca"])["casos"].sum().reset_index()
        figura = px.line(
            anual, x="ano", y="casos", color="doenca", markers=True,
            title="Evolução anual", color_discrete_map=DISEASE_COLORS,
            labels={"ano": "Ano", "casos": "Total de Casos", "doenca": "Doença"},
        )
        anos = sorted(anual["ano"].unique())
        figura.update_xaxes(
            tickmode="array", tickvals=anos,
            ticktext=[str(int(ano)) for ano in anos],
        )
        return figura

    def _estilizar_graficos(self, figuras: list) -> list:
        for figura in figuras:
            figura.update_layout(template="plotly_white", margin={"l": 20, "r": 20, "t": 50, "b": 20})
        return figuras

    def _calcular_indicadores(self, dados: pd.DataFrame) -> tuple:
        mediana = dados["idade"].median()
        return (
            f"{len(dados):,}".replace(",", "."),
            f"{mediana:.0f} anos" if pd.notna(mediana) else "Não informado",
            dados["sexo"].mode().iat[0],
            dados["raca"].mode().iat[0],
        )

    def atualizar_dashboard(self, anos, doencas, municipios):
        if not anos or not doencas or not municipios:
            return self._resultado_vazio("Selecione opções nos filtros para visualizar a análise.")

        dados = self._filtrar_registros(anos, doencas, municipios)
        if dados.empty:
            return self._resultado_vazio("Nenhum registro encontrado com os filtros aplicados.")

        dados = substituir_nao_informado_pela_moda(dados, ["faixa_etaria", "sexo", "raca"])
        figuras = self._estilizar_graficos([
            self._criar_grafico_idade(dados),
            self._criar_grafico_sexo(dados),
            self._criar_grafico_raca(dados),
            self._criar_grafico_ano(dados),
        ])
        return (*self._calcular_indicadores(dados), *figuras)


dashboard_demografico = DashboardDemografico()
app = dashboard_demografico.app


def atualizar_dashboard(anos, doencas, municipios):
    return dashboard_demografico.atualizar_dashboard(anos, doencas, municipios)


if __name__ == "__main__":
    app.run(debug=False, port=8051)
