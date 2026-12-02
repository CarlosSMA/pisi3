"""Aba de classificação: previsão de semanas com alta demanda por unidade.

Lê os resultados gerados por ``python ml/classificar_demanda.py`` (pasta
``resultados_classificacao``); o treinamento não é refeito aqui.
"""

import json
from pathlib import Path

import dash
import numpy as np
import plotly.graph_objects as go
from dash import dash_table, dcc, html


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULTADOS_PATH = PROJECT_ROOT / "resultados_classificacao"
METRICAS_PATH = RESULTADOS_PATH / "metricas_classificacao.json"

CORES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
TINTA = "#1e293b"
TINTA_SECUNDARIA = "#64748b"
GRADE = "#e2e8f0"
EIXO = "#cbd5e1"

NOMES_FEATURES = {
    "unidade_saude": "Unidade de saúde (CNES)",
    "lag_1": "Notificações semana anterior (lag 1)",
    "lag_2": "Notificações há 2 semanas (lag 2)",
    "lag_4": "Notificações há 4 semanas (lag 4)",
    "lag_8": "Notificações há 8 semanas (lag 8)",
    "media_4": "Média móvel (4 semanas)",
    "media_8": "Média móvel (8 semanas)",
    "tendencia_4": "Tendência recente (lag 1 − lag 4)",
    "prop_chikungunya": "Proporção de Chikungunya",
    "prop_dengue": "Proporção de Dengue",
    "semana": "Semana epidemiológica",
    "mes": "Mês do ano",
    "ano": "Ano epidemiológico",
}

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
# Dados e formatação
# ---------------------------------------------------------------------------

def carregar_resultados():
    """Lê o relatório JSON gerado por ``ml/classificar_demanda.py`` ou retorna ``None``."""
    if not METRICAS_PATH.exists():
        return None
    with METRICAS_PATH.open("r", encoding="utf-8") as arquivo:
        return json.load(arquivo)


def _numero(valor, casas=3):
    """Número com vírgula decimal."""
    if valor is None:
        return "—"
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _estilo(figura, titulo, eixo_x, eixo_y, subtitulo=None, altura=420, legenda=True):
    texto = titulo if not subtitulo else (
        f"{titulo}<br><span style='font-size:12px;color:{TINTA_SECUNDARIA}'>{subtitulo}</span>"
    )
    figura.update_layout(
        title={"text": texto, "x": 0, "xanchor": "left", "font": {"size": 16, "color": TINTA}},
        template="plotly_white",
        height=altura + (55 if legenda else 0),
        separators=",.",
        font={"family": "Segoe UI, sans-serif", "color": TINTA_SECUNDARIA, "size": 12},
        margin={"l": 60, "r": 30, "t": 80 if subtitulo else 60, "b": 125 if legenda else 55},
        xaxis_title=eixo_x,
        yaxis_title=eixo_y,
        showlegend=legenda,
        legend={"orientation": "h", "yanchor": "top", "y": -0.28, "xanchor": "left", "x": 0},
        hoverlabel={"bgcolor": "#ffffff", "bordercolor": EIXO, "font": {"color": TINTA}},
    )
    figura.update_xaxes(gridcolor=GRADE, linecolor=EIXO, zeroline=False)
    figura.update_yaxes(gridcolor=GRADE, linecolor=EIXO, zeroline=False)
    return figura


def _vazio(titulo):
    figura = go.Figure()
    figura.add_annotation(
        text="Resultados da classificação não encontrados",
        showarrow=False,
        font={"color": TINTA_SECUNDARIA},
    )
    figura.update_xaxes(visible=False)
    figura.update_yaxes(visible=False)
    return _estilo(figura, titulo, None, None, legenda=False)


# ---------------------------------------------------------------------------
# Gráficos interativos (Plotly)
# ---------------------------------------------------------------------------

def grafico_comparacao_modelos(metricas):
    modelos_dict = metricas["modelos"]
    chaves = [
        ("f1", "F1-Score"),
        ("recall", "Recall (Sensibilidade)"),
        ("precision", "Precisão"),
        ("roc_auc", "ROC-AUC"),
        ("accuracy", "Acurácia"),
    ]
    rotulos = [rotulo for _, rotulo in chaves]
    figura = go.Figure()

    for idx, (modelo, dados) in enumerate(modelos_dict.items()):
        valores = [float(dados.get(chave, 0.0)) for chave, _ in chaves]
        figura.add_trace(go.Bar(
            x=rotulos,
            y=valores,
            name=modelo,
            marker={"color": CORES[idx % len(CORES)], "line": {"width": 0}},
            text=[_numero(v, 2) for v in valores],
            textposition="outside",
            hovertemplate=f"{modelo}<br>%{{x}}: %{{y:.3f}}<extra></extra>",
        ))

    figura.update_layout(barmode="group", bargap=0.22, bargroupgap=0.08)
    figura.update_yaxes(range=[0, 1.12])
    return _estilo(
        figura,
        "Comparação de desempenho dos classificadores",
        "Métrica de avaliação",
        "Pontuação (0 a 1)",
        subtitulo="Avaliação no conjunto de teste temporal (20% finais das semanas)",
    )


def grafico_curvas_roc(metricas):
    modelos_dict = metricas["modelos"]
    figura = go.Figure()

    for idx, (modelo, dados) in enumerate(modelos_dict.items()):
        roc = dados.get("curva_roc")
        if not roc:
            continue
        auc_val = dados.get("roc_auc", 0.0)
        figura.add_trace(go.Scatter(
            x=roc["fpr"],
            y=roc["tpr"],
            mode="lines",
            name=f"{modelo} (AUC = {_numero(auc_val, 3)})",
            line={"color": CORES[idx % len(CORES)], "width": 2.5},
            hovertemplate=f"{modelo}<br>FPR: %{{x:.3f}} · Recall (TPR): %{{y:.3f}}<extra></extra>",
        ))

    figura.add_trace(go.Scatter(
        x=[0, 1],
        y=[0, 1],
        mode="lines",
        name="Aleatório (AUC = 0,500)",
        line={"color": TINTA_SECUNDARIA, "width": 1.3, "dash": "dash"},
        hoverinfo="skip",
    ))
    figura.update_xaxes(range=[-0.01, 1.01])
    figura.update_yaxes(range=[-0.01, 1.03])

    fig = _estilo(
        figura,
        "Curvas ROC — Previsão de semana com alta demanda",
        "Taxa de Falsos Positivos (1 − Especificidade)",
        "Taxa de Verdadeiros Positivos (Recall)",
        subtitulo="Quanto mais próxima do canto superior esquerdo, maior a capacidade discriminativa",
    )
    fig.update_layout(
        legend={
            "orientation": "v",
            "yanchor": "bottom",
            "y": 0.04,
            "xanchor": "right",
            "x": 0.98,
            "bgcolor": "rgba(255, 255, 255, 0.85)",
        },
        margin={"b": 60},
    )
    return fig


def grafico_matriz_confusao(metricas):
    vencedor = metricas["melhor_modelo"]
    matriz = np.asarray(metricas["modelos"][vencedor]["matriz_confusao"], dtype=int)
    classes = ["Demanda Normal (0)", "Alta Demanda (1)"]
    totais_linha = matriz.sum(axis=1, keepdims=True)
    percentuais = np.divide(
        matriz, totais_linha, out=np.zeros_like(matriz, dtype=float), where=totais_linha > 0
    ) * 100

    textos = [
        [f"<b>{matriz[i, j]}</b><br>({_numero(percentuais[i, j], 1)}%)" for j in range(2)]
        for i in range(2)
    ]

    figura = go.Figure(go.Heatmap(
        z=percentuais,
        x=classes,
        y=classes,
        zmin=0,
        zmax=100,
        colorscale=[[0.0, "#fcfcfb"], [1.0, CORES[0]]],
        text=textos,
        texttemplate="%{text}",
        textfont={"size": 14},
        colorbar={"title": "% real", "ticksuffix": "%"},
        hovertemplate="Real: %{y}<br>Previsto: %{x}<br>Proporção: %{z:.1f}%<extra></extra>",
    ))
    figura.update_yaxes(autorange="reversed", showgrid=False)
    figura.update_xaxes(showgrid=False)
    return _estilo(
        figura,
        f"Matriz de confusão — {vencedor}",
        "Classe prevista pelo modelo",
        "Classe real observada",
        subtitulo="Percentuais calculados sobre o total de cada classe real",
        altura=440,
        legenda=False,
    )


def grafico_importancia_variaveis(metricas):
    importancias = metricas.get("importancia_variaveis", {})
    if not importancias:
        return _vazio("Variáveis mais relevantes")

    itens = sorted(importancias.items(), key=lambda item: item[1])
    nomes = [NOMES_FEATURES.get(chave, chave) for chave, _ in itens]
    valores = [float(val) for _, val in itens]

    figura = go.Figure(go.Bar(
        x=valores,
        y=nomes,
        orientation="h",
        marker={"color": CORES[0], "line": {"width": 0}},
        text=[_numero(v, 3) for v in valores],
        textposition="outside",
        hovertemplate="%{y}<br>Importância relativa: %{x:.3f}<extra></extra>",
    ))
    figura.update_xaxes(range=[0, max(valores) * 1.18])
    figura.update_yaxes(showgrid=False)
    return _estilo(
        figura,
        "Variáveis mais relevantes (Random Forest)",
        "Importância relativa",
        None,
        subtitulo="Peso de cada indicador histórico na previsão de pico semanal",
        altura=440,
        legenda=False,
    )


def tabela_comparacao(metricas):
    vencedor = metricas["melhor_modelo"]
    linhas = []
    for modelo, dados in metricas["modelos"].items():
        nome_exibicao = f"{modelo} ★" if modelo == vencedor else modelo
        linhas.append({
            "Modelo": nome_exibicao,
            "F1-Score": _numero(dados.get("f1"), 3),
            "Recall": _numero(dados.get("recall"), 3),
            "Precisão": _numero(dados.get("precision"), 3),
            "ROC-AUC": _numero(dados.get("roc_auc"), 3),
            "Acurácia": _numero(dados.get("accuracy"), 3),
        })
    return linhas


def _kpis(metricas):
    vencedor = metricas["melhor_modelo"]
    dados_vencedor = metricas["modelos"][vencedor]
    limiar = _numero(metricas.get("limiar_alta_demanda"), 1)
    prop_alta = _numero(metricas.get("proporcao_alta_demanda_teste", 0) * 100, 1)
    total_amostras = metricas.get("amostras_treino", 0) + metricas.get("amostras_teste", 0)

    itens = [
        ("Modelo vencedor", vencedor, "maior F1-Score no teste"),
        ("F1-Score", _numero(dados_vencedor["f1"], 3), "equilíbrio entre precisão e recall"),
        ("ROC-AUC", _numero(dados_vencedor["roc_auc"], 3), "de 0,5 a 1,0; maior é melhor"),
        ("Recall (Sensibilidade)", _numero(dados_vencedor["recall"], 3), "picos reais detectados"),
        ("Limiar de alta demanda", f"> {limiar} notif.", "quantil 0,75 no treino"),
        ("Amostras avaliadas", f"{metricas.get('amostras_teste', 0):,}".replace(",", "."),
         f"de {total_amostras:,}".replace(",", ".") + f" ({prop_alta}% alta demanda)"),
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
app.title = "Classificação de alta demanda semanal"

app.layout = html.Div(
    style={"backgroundColor": "#f4f6f9", "fontFamily": "Segoe UI, sans-serif", "padding": "25px"},
    children=[
        html.H1("Classificação de semanas com alta demanda", style={"color": TINTA}),
        html.P(
            "Previsão supervisionada de picos semanais de notificações por unidade de saúde (CNES). "
            "Etapas: agregação semanal → lags e médias móveis → corte temporal (80/20) → balanceamento de classes.",
            style={"color": TINTA_SECUNDARIA},
        ),
        html.Div(id="classif-aviso"),
        html.Div(id="classif-kpis", style={**LINHA, "gap": "16px"}),
        _secao("Desempenho comparativo dos classificadores"),
        html.Div(style=LINHA, children=[
            html.Div(_grafico("grafico-classif-comparacao"), style=CELULA),
            html.Div(_grafico("grafico-classif-roc"), style=CELULA),
        ]),
        _secao("Análise do modelo vencedor e variáveis relevantes"),
        html.Div(style=LINHA, children=[
            html.Div(_grafico("grafico-classif-confusao"), style=CELULA),
            html.Div(_grafico("grafico-classif-importancia"), style=CELULA),
        ]),
        _secao("Resumo numérico dos modelos"),
        html.Div(style=LINHA, children=[
            html.Div(style=CELULA, children=[
                html.H4("Tabela comparativa de métricas", style={"color": TINTA, "margin": "4px 0 12px"}),
                dash_table.DataTable(
                    id="tabela-comparacao-classificacao",
                    columns=[{"name": nome, "id": nome} for nome in [
                        "Modelo", "F1-Score", "Recall", "Precisão", "ROC-AUC", "Acurácia",
                    ]],
                    data=[],
                    style_table={"overflowX": "auto"},
                    style_header={"backgroundColor": "#0f172a", "color": "#ffffff", "fontWeight": "600"},
                    style_cell={"textAlign": "left", "padding": "8px", "whiteSpace": "normal",
                                "height": "auto", "fontFamily": "Segoe UI, sans-serif", "fontSize": "13px"},
                ),
                html.P(
                    "★ Modelo selecionado pelo maior F1-Score no conjunto de teste temporal.",
                    style={"color": TINTA_SECUNDARIA, "fontSize": "12px", "marginTop": "10px"},
                ),
            ]),
        ]),
    ],
)


def atualizar_dashboard():
    metricas = carregar_resultados()
    if metricas is None:
        aviso = html.Div(
            "Execute python ml/classificar_demanda.py para gerar os resultados da classificação.",
            style={
                "backgroundColor": "#fff7ed",
                "color": "#9a3412",
                "border": "1px solid #fed7aa",
                "borderRadius": "8px",
                "padding": "12px",
                "marginBottom": "20px",
            },
        )
        return (
            aviso,
            [],
            _vazio("Comparação de desempenho dos classificadores"),
            _vazio("Curvas ROC"),
            _vazio("Matriz de confusão"),
            _vazio("Variáveis mais relevantes"),
            [],
        )

    return (
        None,
        _kpis(metricas),
        grafico_comparacao_modelos(metricas),
        grafico_curvas_roc(metricas),
        grafico_matriz_confusao(metricas),
        grafico_importancia_variaveis(metricas),
        tabela_comparacao(metricas),
    )