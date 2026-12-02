"""Gráficos da classificação supervisionada de alta demanda semanal.

Mantém a mesma identidade visual de ``clustering_plots.py`` e gera:
1. Comparação das métricas entre os algoritmos (Regressão Logística, Random Forest, SVM);
2. Curva ROC comparativa;
3. Matriz de confusão do modelo vencedor;
4. Importância das variáveis (Feature Importance).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

CORES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
SUPERFICIE = "#fcfcfb"
TINTA = "#0b0b0b"
TINTA_SECUNDARIA = "#52514e"
GRADE = "#e1e0d9"
EIXO = "#c3c2b7"

NOMES_FEATURES = {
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
    "unidade_saude": "Unidade de saúde (CNES)",
    "ano": "Ano epidemiológico",
}


def _pyplot():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "figure.facecolor": SUPERFICIE, "axes.facecolor": SUPERFICIE, "savefig.facecolor": SUPERFICIE,
        "font.family": "sans-serif", "font.size": 10,
        "text.color": TINTA, "axes.labelcolor": TINTA_SECUNDARIA, "axes.titlecolor": TINTA,
        "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.titlepad": 12, "axes.labelsize": 11,
        "axes.edgecolor": EIXO, "axes.spines.top": False, "axes.spines.right": False,
        "xtick.color": TINTA_SECUNDARIA, "ytick.color": TINTA_SECUNDARIA,
        "grid.color": GRADE, "grid.linewidth": .8, "legend.frameon": False, "axes.axisbelow": True,
        "lines.linewidth": 2,
    })
    return plt


def _salvar(figura, destino: Path) -> Path:
    figura.tight_layout()
    figura.savefig(destino, dpi=150)
    import matplotlib.pyplot as plt

    plt.close(figura)
    return destino


def grafico_comparacao_modelos(relatorio: dict[str, Any], destino: Path) -> Path:
    """Barras agrupadas comparando Acurácia, Precisão, Recall, F1 e ROC-AUC por modelo."""
    plt = _pyplot()
    modelos_dict = relatorio["modelos"]
    nomes_modelos = list(modelos_dict.keys())
    metricas_chaves = [
        ("f1", "F1-Score"),
        ("recall", "Recall (Sensibilidade)"),
        ("precision", "Precisão"),
        ("roc_auc", "ROC-AUC"),
        ("accuracy", "Acurácia"),
    ]

    x = np.arange(len(metricas_chaves))
    largura = 0.72 / max(len(nomes_modelos), 1)
    figura, eixo = plt.subplots(figsize=(11, 6))

    for idx, modelo in enumerate(nomes_modelos):
        valores = [float(modelos_dict[modelo].get(chave, 0.0)) for chave, _ in metricas_chaves]
        deslocamento = (idx - (len(nomes_modelos) - 1) / 2) * largura
        barras = eixo.bar(
            x + deslocamento, valores, width=largura * 0.92,
            color=CORES[idx % len(CORES)], label=modelo, zorder=3
        )
        for barra, val in zip(barras, valores):
            eixo.text(
                barra.get_x() + barra.get_width() / 2, val + 0.015,
                f"{val:.2f}", ha="center", va="bottom", fontsize=8.5, color=TINTA
            )

    eixo.set(
        xticks=x,
        xticklabels=[rotulo for _, rotulo in metricas_chaves],
        ylabel="Pontuação (0 a 1)",
        ylim=(0, 1.12),
        title="Comparação de desempenho dos classificadores (previsão de alta demanda)",
    )
    eixo.grid(axis="y")
    eixo.legend(loc="upper right")
    return _salvar(figura, destino)


def grafico_curvas_roc(relatorio: dict[str, Any], destino: Path) -> Path:
    """Curva ROC comparando todos os modelos treinados."""
    plt = _pyplot()
    modelos_dict = relatorio["modelos"]
    figura, eixo = plt.subplots(figsize=(9, 7))

    for idx, (modelo, dados) in enumerate(modelos_dict.items()):
        roc = dados.get("curva_roc")
        if not roc:
            continue
        auc_val = dados.get("roc_auc", 0.0)
        eixo.plot(
            roc["fpr"], roc["tpr"],
            color=CORES[idx % len(CORES)],
            label=f"{modelo} (AUC = {auc_val:.3f})",
            zorder=3,
        )

    eixo.plot([0, 1], [0, 1], linestyle="--", color=TINTA_SECUNDARIA, linewidth=1.2, label="Aleatório (AUC = 0.500)")
    eixo.set(
        xlim=(-0.01, 1.01), ylim=(-0.01, 1.03),
        xlabel="Taxa de Falsos Positivos (1 − Especificidade)",
        ylabel="Taxa de Verdadeiros Positivos (Recall)",
        title="Curvas ROC — Previsão de semana com alta demanda",
    )
    eixo.grid(True)
    eixo.legend(loc="lower right")
    return _salvar(figura, destino)


def grafico_matriz_confusao(relatorio: dict[str, Any], destino: Path) -> Path:
    """Matriz de confusão do modelo selecionado como melhor."""
    from matplotlib.colors import LinearSegmentedColormap

    plt = _pyplot()
    vencedor = relatorio["melhor_modelo"]
    matriz = np.asarray(relatorio["modelos"][vencedor]["matriz_confusao"], dtype=int)
    classes = ["Demanda Normal (0)", "Alta Demanda (1)"]
    totais_linha = matriz.sum(axis=1, keepdims=True)
    percentuais = np.divide(matriz, totais_linha, out=np.zeros_like(matriz, dtype=float), where=totais_linha > 0) * 100

    mapa_azul = LinearSegmentedColormap.from_list("paleta_azul", [SUPERFICIE, CORES[0]])
    from matplotlib.colors import LinearSegmentedColormap

    mapa_azul = LinearSegmentedColormap.from_list("paleta_azul", [SUPERFICIE, CORES[0]])
    figura, eixo = plt.subplots(figsize=(7.5, 6))
    im = eixo.imshow(percentuais, cmap=mapa_azul, vmin=0, vmax=100)
    figura.colorbar(im, ax=eixo, fraction=0.046, pad=0.04, label="% da classe real")

    for i in range(matriz.shape[0]):
        for j in range(matriz.shape[1]):
            cor_texto = "white" if percentuais[i, j] > 55 else TINTA
            eixo.text(
                j, i, f"{matriz[i, j]}\n({percentuais[i, j]:.1f}%)",
                ha="center", va="center", color=cor_texto, fontsize=11, fontweight="bold"
            )

    eixo.set(
        xticks=[0, 1], yticks=[0, 1],
        xticklabels=classes, yticklabels=classes,
        xlabel="Classe prevista pelo modelo",
        ylabel="Classe real observada",
        title=f"Matriz de confusão — {vencedor}",
    )
    eixo.spines["top"].set_visible(True)
    eixo.spines["right"].set_visible(True)
    return _salvar(figura, destino)


def grafico_importancia_variaveis(relatorio: dict[str, Any], destino: Path) -> Path:
    """Barras horizontais com as variáveis mais relevantes para prever alta demanda."""
    plt = _pyplot()
    importancias = relatorio.get("importancia_variaveis", {})
    if not importancias:
        raise ValueError("O relatório não contém 'importancia_variaveis'")

    itens = sorted(importancias.items(), key=lambda item: item[1])
    nomes = [NOMES_FEATURES.get(chave, chave) for chave, _ in itens]
    valores = [float(val) for _, val in itens]

    figura, eixo = plt.subplots(figsize=(10, max(5, 0.48 * len(itens) + 1.5)))
    y = np.arange(len(itens))
    barras = eixo.barh(y, valores, color=CORES[0], height=0.65, zorder=3)

    for barra, val in zip(barras, valores):
        eixo.text(
            val + max(valores) * 0.015, barra.get_y() + barra.get_height() / 2,
            f"{val:.3f}", va="center", ha="left", fontsize=9, color=TINTA
        )

    eixo.set(
        yticks=y, yticklabels=nomes,
        xlabel="Impacto médio absoluto SHAP na saída do modelo",
        xlim=(0, max(valores) * 1.15),
        title=f"Impacto médio absoluto SHAP — {relatorio['melhor_modelo']}",
    )
    eixo.grid(axis="x")
    return _salvar(figura, destino)


def grafico_shap_global(relatorio: dict[str, Any], destino: Path) -> Path:
    """Distribuição das contribuições SHAP por variável no teste."""
    plt = _pyplot()
    valores = relatorio.get("shap", {}).get("valores_por_amostra", {})
    if not valores:
        raise ValueError("O relatório não contém valores SHAP por amostra")
    itens = sorted(
        valores.items(),
        key=lambda item: float(relatorio["shap"]["importancia_media_abs"][item[0]]),
    )
    figura, eixo = plt.subplots(figsize=(10, max(5, 0.48 * len(itens) + 1)))
    rng = np.random.default_rng(42)
    for linha, (nome, contribuicoes) in enumerate(itens):
        contribuicoes = np.asarray(contribuicoes, dtype=float)
        jitter = rng.uniform(-0.22, 0.22, len(contribuicoes))
        eixo.scatter(contribuicoes, linha + jitter, s=18, alpha=0.6, color=CORES[0], linewidths=0)
    eixo.axvline(0, color=TINTA_SECUNDARIA, linestyle="--", linewidth=1)
    eixo.set(
        yticks=np.arange(len(itens)),
        yticklabels=[NOMES_FEATURES.get(nome, nome) for nome, _ in itens],
        xlabel=f"Contribuição SHAP para {relatorio['shap'].get('saida_explicada', 'a saída do modelo')}",
        title=f"Distribuição SHAP por variável — {relatorio['melhor_modelo']}",
    )
    eixo.grid(axis="x")
    return _salvar(figura, destino)


def gerar_graficos_classificacao_demanda(
    relatorio: dict[str, Any], pasta: str | Path
) -> list[Path]:
    """Gera todos os gráficos da classificação a partir do dicionário de métricas."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    funcoes = {
        "01_comparacao_modelos.png": grafico_comparacao_modelos,
        "02_curvas_roc.png": grafico_curvas_roc,
        "03_matriz_confusao.png": grafico_matriz_confusao,
        "04_importancia_variaveis.png": grafico_importancia_variaveis,
        "05_shap_importancia.png": grafico_shap_global,
    }
    caminhos: list[Path] = []
    for nome_arquivo, funcao in funcoes.items():
        if nome_arquivo == "04_importancia_variaveis.png" and not relatorio.get("importancia_variaveis"):
            continue
        if nome_arquivo == "05_shap_importancia.png" and not relatorio.get("shap", {}).get("importancia_media_abs"):
            continue
        caminhos.append(funcao(relatorio, pasta / nome_arquivo))
    return caminhos


def _exemplo_relatorio() -> dict[str, Any]:
    """Estrutura padrão esperada do JSON gerado pelos modelos de classificação."""
    return {
        "melhor_modelo": "Random Forest",
        "limiar_alta_demanda": 6.0,
        "modelos": {
            "Regressão Logística": {
                "accuracy": 0.78, "precision": 0.61, "recall": 0.74, "f1": 0.67, "roc_auc": 0.83,
                "matriz_confusao": [[410, 95], [52, 148]],
                "curva_roc": {"fpr": [0.0, 0.08, 0.19, 0.42, 1.0], "tpr": [0.0, 0.51, 0.74, 0.89, 1.0]},
            },
            "Random Forest": {
                "accuracy": 0.84, "precision": 0.71, "recall": 0.79, "f1": 0.75, "roc_auc": 0.89,
                "matriz_confusao": [[441, 64], [42, 158]],
                "curva_roc": {"fpr": [0.0, 0.05, 0.13, 0.31, 1.0], "tpr": [0.0, 0.62, 0.79, 0.93, 1.0]},
            },
            "SVM (RBF)": {
                "accuracy": 0.81, "precision": 0.66, "recall": 0.76, "f1": 0.71, "roc_auc": 0.86,
                "matriz_confusao": [[426, 79], [48, 152]],
                "curva_roc": {"fpr": [0.0, 0.07, 0.16, 0.36, 1.0], "tpr": [0.0, 0.56, 0.76, 0.91, 1.0]},
            },
        },
        "importancia_variaveis": {
            "lag_1": 0.31,
            "media_4": 0.24,
            "media_8": 0.15,
            "lag_2": 0.11,
            "tendencia_4": 0.08,
            "semana": 0.06,
            "prop_chikungunya": 0.05,
        },
    }


if __name__ == "__main__":
    json_path = Path("resultados_classificacao/metricas_classificacao.json")
    dados = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else _exemplo_relatorio()
    gerados = gerar_graficos_classificacao_demanda(dados, Path("resultados_classificacao/graficos"))
    print("Gráficos gerados com sucesso:")
    for caminho in gerados:
        print(f" - {caminho}")
