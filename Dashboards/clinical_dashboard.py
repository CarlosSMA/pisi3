"""Dashboard de vigilância clínica e laboratorial das arboviroses."""

if __package__:
    from .tratamento_dados import (
        INTERVALS,
        carregar_dados_tratados,
        substituir_nao_informado_pela_moda,
    )
else:
    from tratamento_dados import (
        INTERVALS,
        carregar_dados_tratados,
        substituir_nao_informado_pela_moda,
    )

import dash
import pandas as pd
import plotly.express as px
from dash import Input, Output, dash_table, dcc, html


DISEASE_COLORS = {"Dengue": "#cd73b8", "Chikungunya": "#9648BA", "Zika": "#b96433"}
RESULT_COLORS = {
    "Reagente / positivo": "#dc2626", "Não reagente / negativo": "#3b82f6",
    "Inconclusivo": "#d9a106", "Não realizado": "#94aeb8", "Não informado": "#c592ce",
}
CRITERIA_COLORS = {
    "Clínico-epidemiológico": "#c1902e", "Laboratorial": "#b63737",
    "Em investigação": "#9437bc", "Não informado": "#5e656e",
}
SEROTYPE_COLORS = {
    "DENV-1": "#f5f10b", "DENV-2": "#ff7700", "DENV-3": "#ff0000", "DENV-4": "#78350f",
}


class DashboardClinico:
    PANEL_STYLE = {
        "flex": "1", "minWidth": "450px", "backgroundColor": "#fff",
        "padding": "15px", "borderRadius": "10px",
        "boxShadow": "0 2px 8px rgba(0,0,0,.08)",
    }

    def __init__(self) -> None:
        self.df = carregar_dados_tratados()
        self.app = dash.Dash(__name__)
        self.app.title = "Vigilância clínica e laboratorial das arboviroses"
        self.symptom_columns = [c for c in self.df.columns if c.startswith("sintoma_")]
        self.exam_columns = [c for c in self.df.columns if c.startswith("exame_")]
        self.statuses = [
            "Confirmado", "Descartado", "Inconclusivo",
            "Em investigação / sem classificação",
        ]
        self.statuses += [s for s in self.df["situacao"].unique() if s not in self.statuses]
        self.app.layout = self._criar_layout()
        self._registrar_callbacks()

    @staticmethod
    def _options(values):
        return [{"label": str(value), "value": value} for value in values]

    @staticmethod
    def _figure(figure):
        figure.update_layout(
            template="plotly_white",
            margin={"l": 20, "r": 20, "t": 50, "b": 20},
            legend_title_text="",
        )
        return figure

    def _empty(self, title):
        return self._figure(px.scatter(title=title))

    def _criar_layout(self):
        anos = sorted(self.df["ano"].unique())
        doencas = sorted(self.df["doenca"].unique())
        controls = [
            ("Ano", dcc.Dropdown(id="filtro-ano", options=self._options(anos), value=anos, multi=True), 1, 200),
            ("Doença", dcc.Dropdown(id="filtro-doenca", options=self._options(doencas), value=doencas, multi=True), 1, 200),
            ("Situação do caso", dcc.Checklist(
                id="filtro-situacao", options=self._options(self.statuses), value=self.statuses,
                inline=True, inputStyle={"marginRight": "4px"},
                labelStyle={"marginRight": "14px"}), 2, 300),
            ("Semana epidemiológica (notificação)", dcc.RangeSlider(
                id="filtro-semana", min=1, max=53, step=1, value=[1, 53],
                marks={week: str(week) for week in range(1, 54, 4)},
                tooltip={"placement": "bottom", "always_visible": False}), 3, 300),
        ]
        filtros = [
            html.Div([html.Label(label), component],
                     style={"flex": str(flex), "minWidth": f"{width}px"})
            for label, component, flex, width in controls
        ]
        kpis = [
            ("Registros", "kpi-total"), ("Confirmados", "kpi-confirmados"),
            ("Confirmados por laboratório", "kpi-laboratorio"),
            ("Mediana sintomas → notificação", "kpi-notificacao"),
            ("Mediana notificação → encerramento", "kpi-encerramento"),
        ]
        chart_tabs = [
            ("Sintomas", ["grafico-sintomas", "grafico-sintomas-caracteristicos"]),
            ("Confirmação diagnóstica", [
                "grafico-criterio", "grafico-classificacao", "grafico-exames", "grafico-sorotipo",
            ]),
            ("Prazos", ["grafico-intervalos", "grafico-intervalos-ano"]),
        ]
        tabs = [
            dcc.Tab(label=label, children=html.Div(
                [html.Div(dcc.Graph(id=graph), style=self.PANEL_STYLE) for graph in graphs],
                style={"display": "flex", "gap": "20px", "flexWrap": "wrap", "paddingTop": "20px"},
            ))
            for label, graphs in chart_tabs
        ]
        tabs.append(dcc.Tab(label="Tabela detalhada", children=html.Div([
            html.P("Registros filtrados pelos controles acima. Use os campos do cabeçalho para filtrar e ordenar cada coluna.",
                   style={"color": "#475569"}),
            dash_table.DataTable(
                id="tabela", page_size=20, sort_action="native", filter_action="native",
                style_table={"overflowX": "auto"},
                style_cell={"fontFamily": "Segoe UI, sans-serif", "fontSize": "13px", "padding": "6px"},
                style_header={"backgroundColor": "#e2e8f0", "fontWeight": "bold"},
            ),
        ], style={**self.PANEL_STYLE, "marginTop": "20px"})))
        return html.Div(
            [
                html.H1("Vigilância clínica e laboratorial das arboviroses",
                        style={"color": "#1e293b"}),
                html.P("Sintomas, critério de confirmação, resultados de exames e prazos de notificação, "
                       "investigação e encerramento dos registros de Dengue, Chikungunya e Zika."),
                html.Div(filtros, style={"display": "flex", "gap": "20px", "flexWrap": "wrap",
                                         "backgroundColor": "#fff", "padding": "15px",
                                         "borderRadius": "10px", "marginBottom": "20px"}),
                html.Div([html.Div([html.P(label), html.H2(id=identifier)],
                                   style={**self.PANEL_STYLE, "minWidth": "180px"})
                          for label, identifier in kpis],
                         style={"display": "flex", "gap": "16px", "flexWrap": "wrap"}),
                html.Br(),
                dcc.Tabs(tabs),
            ],
            style={"backgroundColor": "#f4f6f9", "fontFamily": "Segoe UI, sans-serif",
                   "padding": "25px"},
        )

    def _symptom_figures(self, filtered):
        with_symptoms = filtered.dropna(subset=self.symptom_columns, how="all")
        if with_symptoms.empty:
            note = "Sem campos de sintomas nos arquivos selecionados (os CSVs de Zika não trazem sinais clínicos)."
            return self._empty(note), self._empty(note)
        prevalence = (with_symptoms.groupby("doenca")[self.symptom_columns].mean() * 100).rename(
            columns=lambda column: column.removeprefix("sintoma_"))
        tidy = prevalence.reset_index().melt(id_vars="doenca", var_name="sintoma", value_name="percentual")
        order = prevalence.mean().sort_values().index.tolist()
        symptoms = self._figure(px.bar(
            tidy, y="sintoma", x="percentual", color="doenca", barmode="group",
            orientation="h", category_orders={"sintoma": order},
            color_discrete_map=DISEASE_COLORS,
            title="Frequência de sintomas por arbovirose (% dos registros com sintomas informados)",
            labels={"percentual": "% dos registros", "sintoma": "", "doenca": ""}))
        symptoms.update_layout(height=520)
        if len(prevalence) < 2:
            characteristic = self._empty("Selecione ao menos duas doenças com sintomas informados para comparar.")
        else:
            others = prevalence.apply(lambda row: prevalence.drop(row.name).mean(), axis=1)
            difference = (prevalence - others).reset_index().melt(id_vars="doenca", var_name="sintoma", value_name="diferenca")
            characteristic = self._figure(px.bar(
                difference, y="sintoma", x="diferenca", color="doenca",
                barmode="group", orientation="h",
                category_orders={"sintoma": order}, color_discrete_map=DISEASE_COLORS,
                title="Sintomas característicos: diferença (p.p.) em relação às demais arboviroses",
                labels={"diferenca": "pontos percentuais acima (+) ou abaixo (−) das demais",
                        "sintoma": "", "doenca": ""}))
            characteristic.update_layout(height=520)
        return symptoms, characteristic

    def _confirmation_figures(self, filtered):
        filtered = substituir_nao_informado_pela_moda(filtered, ["criterio", "classificacao", *self.exam_columns])
        criteria = filtered.groupby(["doenca", "criterio"]).size().reset_index(name="casos")
        criteria["percentual"] = criteria["casos"] / criteria.groupby("doenca")["casos"].transform("sum") * 100
        criteria_figure = self._figure(px.bar(
            criteria, x="doenca", y="percentual", color="criterio", barmode="stack",
            title="Critério de confirmação/descarte por arbovirose",
            color_discrete_map=CRITERIA_COLORS,
            labels={"percentual": "% dos registros", "doenca": "", "criterio": ""},
            hover_data={"casos": True}))
        classification = filtered.groupby(["doenca", "classificacao"]).size().reset_index(name="casos")
        classification_figure = self._figure(px.bar(
            classification, x="classificacao", y="casos", color="doenca",
            barmode="group", color_discrete_map=DISEASE_COLORS,
            title="Classificação final dos registros",
            labels={"casos": "Registros", "classificacao": "", "doenca": ""}))
        exams = filtered.melt(id_vars="doenca", value_vars=self.exam_columns,
                              var_name="exame", value_name="resultado")
        exams["exame"] = exams["exame"].str.removeprefix("exame_")
        exams = exams[exams["resultado"] != "Não disponível"].groupby(["exame", "resultado"]).size().reset_index(name="casos")
        if exams.empty:
            exams_figure = self._empty("Nenhum resultado de exame informado nos registros selecionados.")
        else:
            exams_figure = self._figure(px.bar(
                exams, x="exame", y="casos", color="resultado", barmode="stack",
                color_discrete_map=RESULT_COLORS,
                title="Resultados dos exames laboratoriais",
                category_orders={"resultado": list(RESULT_COLORS)},
                labels={"casos": "Exames registrados", "exame": "", "resultado": ""}))
        serotype = filtered.dropna(subset=["sorotipo"]).groupby(["ano", "sorotipo"]).size().reset_index(name="casos")
        if serotype.empty:
            serotype_figure = self._empty("Nenhum sorotipo de dengue identificado nos registros selecionados.")
        else:
            serotype_figure = self._figure(px.bar(
                serotype, x="ano", y="casos", color="sorotipo", barmode="stack",
                title="Sorotipos de dengue identificados por ano",
                color_discrete_map=SEROTYPE_COLORS,
                labels={"casos": "Registros", "ano": "", "sorotipo": ""}))
            serotype_figure.update_xaxes(type="category")
        return criteria_figure, classification_figure, exams_figure, serotype_figure

    def _interval_figures(self, filtered):
        intervals = filtered.melt(id_vars=["doenca", "ano"], value_vars=list(INTERVALS),
                                  var_name="intervalo", value_name="dias").dropna(subset=["dias"])
        intervals["intervalo"] = intervals["intervalo"].map(INTERVALS)
        if intervals.empty:
            note = "Sem datas válidas para calcular intervalos nos registros selecionados."
            return self._empty(note), self._empty(note)
        distribution = self._figure(px.histogram(
            intervals, x="dias", color="doenca", facet_row="intervalo",
            barmode="overlay", histnorm="percent", nbins=30, opacity=0.7,
            color_discrete_map=DISEASE_COLORS,
            category_orders={"intervalo": list(INTERVALS.values())},
            title="Distribuição percentual dos intervalos por doença",
            labels={"dias": "Dias", "percent": "% dos registros", "doenca": ""}))
        distribution.update_layout(height=820)
        distribution.update_yaxes(matches=None, rangemode="tozero")
        distribution.for_each_annotation(lambda annotation: annotation.update(
            text=annotation.text.replace("intervalo=", "")))
        yearly = intervals.groupby(["ano", "doenca", "intervalo"])["dias"].median().reset_index()
        yearly_figure = self._figure(px.line(
            yearly, x="ano", y="dias", color="doenca", line_dash="intervalo",
            markers=True, color_discrete_map=DISEASE_COLORS,
            title="Mediana dos intervalos por ano",
            labels={"dias": "Dias (mediana)", "ano": "", "doenca": "", "intervalo": ""}))
        yearly_figure.update_xaxes(type="category")
        return distribution, yearly_figure

    @staticmethod
    def _table(filtered):
        columns = {
            "doenca": "Doença", "ano": "Ano", "semana": "Semana", "dt_sintomas": "Sintomas",
            "dt_notificacao": "Notificação", "classificacao": "Classificação", "criterio": "Critério",
            "exame_NS1": "NS1", "exame_RT-PCR": "RT-PCR", "exame_Sorologia IgM (dengue)": "Sorologia",
            "exame_Sorologia IgM chik. (S1)": "IgM chik.", "sorotipo": "Sorotipo",
            "dias_sintoma_notificacao": "Dias até notificar", "dias_notificacao_encerramento": "Dias até encerrar",
        }
        table = filtered[list(columns)].rename(columns=columns).sort_values(["Ano", "Semana"], ascending=False)
        for column in ("Sintomas", "Notificação"):
            table[column] = table[column].dt.strftime("%d/%m/%Y")
        table = table.head(5000)
        return (table.astype(object).where(table.notna(), None).to_dict("records"),
                [{"name": name, "id": name} for name in table.columns])

    def atualizar_dashboard(self, selected_years, selected_diseases, selected_statuses, week_range):
        if not selected_years or not selected_diseases or not selected_statuses:
            empty = self._empty("Selecione opções nos filtros para visualizar a análise.")
            return "0", "—", "—", "—", "—", *([empty] * 8), [], []

        filtered = self.df[
            self.df["ano"].isin(selected_years)
            & self.df["doenca"].isin(selected_diseases)
            & self.df["situacao"].isin(selected_statuses)
            & self.df["semana"].between(week_range[0], week_range[1])
        ]
        if filtered.empty:
            empty = self._empty("Nenhum registro encontrado com os filtros aplicados.")
            return "0", "—", "—", "—", "—", *([empty] * 8), [], []

        confirmed = filtered[filtered["situacao"] == "Confirmado"]
        laboratory = (confirmed["criterio"] == "Laboratorial").mean() * 100 if len(confirmed) else None
        onset_median = filtered["dias_sintoma_notificacao"].median()
        closing_median = filtered["dias_notificacao_encerramento"].median()
        return (
            f"{len(filtered):,}".replace(",", "."),
            f"{len(confirmed):,} ({len(confirmed) / len(filtered) * 100:.1f}%)".replace(",", "."),
            f"{laboratory:.1f}%" if laboratory is not None else "—",
            f"{onset_median:.0f} dias" if pd.notna(onset_median) else "—",
            f"{closing_median:.0f} dias" if pd.notna(closing_median) else "—",
            *self._symptom_figures(filtered),
            *self._confirmation_figures(filtered),
            *self._interval_figures(filtered),
            *self._table(filtered),
        )

    def _registrar_callbacks(self) -> None:
        @self.app.callback(
            Output("kpi-total", "children"), Output("kpi-confirmados", "children"),
            Output("kpi-laboratorio", "children"), Output("kpi-notificacao", "children"),
            Output("kpi-encerramento", "children"), Output("grafico-sintomas", "figure"),
            Output("grafico-sintomas-caracteristicos", "figure"),
            Output("grafico-criterio", "figure"), Output("grafico-classificacao", "figure"),
            Output("grafico-exames", "figure"), Output("grafico-sorotipo", "figure"),
            Output("grafico-intervalos", "figure"), Output("grafico-intervalos-ano", "figure"),
            Output("tabela", "data"), Output("tabela", "columns"),
            Input("filtro-ano", "value"), Input("filtro-doenca", "value"),
            Input("filtro-situacao", "value"), Input("filtro-semana", "value"),
        )
        def atualizar_callback(anos, doencas, situacoes, semanas):
            return self.atualizar_dashboard(anos, doencas, situacoes, semanas)


dashboard_clinico = DashboardClinico()
app = dashboard_clinico.app


def atualizar_dashboard(selected_years, selected_diseases, selected_statuses, week_range):
    return dashboard_clinico.atualizar_dashboard(
        selected_years, selected_diseases, selected_statuses, week_range)


if __name__ == "__main__":
    app.run(debug=False, port=8055)
