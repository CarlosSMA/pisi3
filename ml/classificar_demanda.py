"""Treina e compara classificadores para prever semanas de alta demanda por unidade."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from imblearn.over_sampling import SMOTENC

if __package__:
    from .classification_plots import gerar_graficos_classificacao_demanda
    from .config import RANDOM_STATE
    from .data import UNIDADE_NAO_INFORMADA, carregar_tabela_tratada
    from .features import criar_features
else:
    from classification_plots import gerar_graficos_classificacao_demanda
    from config import RANDOM_STATE
    from data import UNIDADE_NAO_INFORMADA, carregar_tabela_tratada
    from features import criar_features


DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "dados_tratados"


def preparar_base_demanda_unidade(pasta_dados: Path, limiar_alta: float = 6.0) -> tuple[pd.DataFrame, pd.DataFrame, float]:
    """Agrega notificações totais da unidade por semana e cria alvo binário de alta demanda."""
    tabela_agravos = carregar_tabela_tratada(pasta_dados)
    tabela_agravos = tabela_agravos[tabela_agravos["unidade_saude"].ne(UNIDADE_NAO_INFORMADA)].copy()

    # Soma todos os agravos para medir a demanda total da unidade na semana
    demanda_unidade = (
        tabela_agravos.groupby(["inicio_semana", "unidade_saude"], as_index=False)["novas_notificacoes"]
        .sum()
        .assign(doenca="todas")
    )

    # Reutiliza criar_features (lags, médias móveis, tendência e alvo futuro)
    df = criar_features(demanda_unidade, horizonte=1)
    features_cols = [
        "unidade_saude", "ano", "semana", "mes",
        "lag_1", "lag_2", "lag_4", "lag_8",
        "media_4", "media_8", "tendencia_4",
    ]
    df = df.dropna(subset=features_cols + ["alvo"]).copy()

    # Divisão temporal (80% treino / 20% teste)
    datas = sorted(df["inicio_semana"].unique())
    corte = pd.Timestamp(datas[max(0, int(len(datas) * 0.8) - 1)])
    treino = df[df["inicio_semana"] <= corte].copy()
    teste = df[df["inicio_semana"] > corte].copy()

    # O artigo define alta demanda como mais de seis notificações na semana.
    limiar = float(limiar_alta)

    treino["alvo_binario"] = (treino["alvo"] > limiar).astype(int)
    teste["alvo_binario"] = (teste["alvo"] > limiar).astype(int)

    return treino, teste, limiar


def executar_classificacao(
    pasta_dados: Path = DEFAULT_DATA_PATH,
    pasta_saida: Path = Path("resultados_classificacao"),
) -> dict:
    treino, teste, limiar = preparar_base_demanda_unidade(pasta_dados)

    cat_cols = ["unidade_saude"]
    num_cols = ["ano", "semana", "mes", "lag_1", "lag_2", "lag_4", "lag_8", "media_4", "media_8", "tendencia_4"]
    feature_cols = cat_cols + num_cols

    preprocessador = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
        ("num", StandardScaler(), num_cols),
    ])

    # SMOTE-NC is applied only after the chronological split and only to train.
    y_train = treino["alvo_binario"].to_numpy()
    contagens = np.bincount(y_train, minlength=2)
    if np.count_nonzero(contagens) < 2 or contagens.min() < 2:
        raise ValueError(
            "SMOTE-NC precisa de pelo menos 2 amostras em cada classe no treino; "
            f"contagens encontradas: {contagens.tolist()}"
        )
    k_vizinhos = min(5, int(contagens.min()) - 1)
    amostrador = SMOTENC(
        categorical_features=[feature_cols.index(col) for col in cat_cols],
        random_state=RANDOM_STATE,
        k_neighbors=k_vizinhos,
    )
    x_train_balanceado, y_train_balanceado = amostrador.fit_resample(
        treino[feature_cols], y_train
    )
    contagens_balanceadas = np.bincount(y_train_balanceado, minlength=2)

    modelos = {
        "Regressão Logística": LogisticRegression(
            max_iter=1000, random_state=RANDOM_STATE
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=250, min_samples_leaf=2,
            random_state=RANDOM_STATE, n_jobs=-1
        ),
        # Use the SVM margin directly; its internal probability calibration
        # would split already-synthetic rows into folds.
        "SVM (RBF)": SVC(random_state=RANDOM_STATE),
    }

    x_bal = preprocessador.fit_transform(x_train_balanceado)
    x_test = preprocessador.transform(teste[feature_cols])
    resultados_modelos = {}

    y_test = teste["alvo_binario"].to_numpy()

    for nome, estimador in modelos.items():
        estimador.fit(x_bal, y_train_balanceado)

        y_pred = estimador.predict(x_test)
        y_score = _pontuacao_classe_positiva(estimador, x_test)
        fpr, tpr, _ = roc_curve(y_test, y_score)

        resultados_modelos[nome] = {
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
            "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, y_score)), 4),
            "matriz_confusao": confusion_matrix(y_test, y_pred).tolist(),
            "curva_roc": {
                "fpr": np.round(fpr, 4).tolist(),
                "tpr": np.round(tpr, 4).tolist(),
            },
        }

    melhor = max(resultados_modelos, key=lambda m: resultados_modelos[m]["f1"])

    # Model-agnostic SHAP explanations on a deterministic sample of held-out rows.
    import shap
    estimador_vencedor = modelos[melhor]
    tipo_saida_shap = (
        "margem de decisão SVM" if hasattr(estimador_vencedor, "decision_function")
        and not hasattr(estimador_vencedor, "predict_proba")
        else "probabilidade da classe alta demanda"
    )
    x_balanceado_trans = preprocessador.transform(x_train_balanceado)
    indices_bg = np.linspace(0, len(x_balanceado_trans) - 1, min(40, len(x_balanceado_trans)), dtype=int)
    indices_exp = np.linspace(0, len(x_test) - 1, min(60, len(x_test)), dtype=int)
    fundo = x_balanceado_trans[indices_bg]
    amostras_exp = x_test[indices_exp]
    explicador = shap.Explainer(
        lambda valores: _pontuacao_classe_positiva(estimador_vencedor, valores),
        shap.maskers.Independent(fundo),
        algorithm="permutation",
        feature_names=preprocessador.get_feature_names_out().tolist(),
    )
    valores_shap = np.asarray(
        explicador(amostras_exp, max_evals=2 * amostras_exp.shape[1] + 1).values
    )
    if valores_shap.ndim == 3:
        valores_shap = valores_shap[:, :, 0]
    nomes_trans = preprocessador.get_feature_names_out()
    agrupados: dict[str, list[int]] = {}
    for indice, nome in enumerate(nomes_trans):
        feature = "unidade_saude" if nome.startswith("cat__unidade_saude_") else nome.replace("num__", "")
        agrupados.setdefault(feature, []).append(indice)
    valores_por_feature = {
        feature: valores_shap[:, indices].sum(axis=1)
        for feature, indices in agrupados.items()
    }
    shap_importancias = {
        feature: round(float(np.abs(valores).mean()), 6)
        for feature, valores in sorted(
            valores_por_feature.items(), key=lambda item: float(np.abs(item[1]).mean()), reverse=True
        )
    }

    relatorio = {
        "melhor_modelo": melhor,
        "limiar_alta_demanda": limiar,
        "criterio_limiar": "Alta demanda = mais de 6 notificações na semana seguinte",
        "amostras_treino": int(len(treino)),
        "amostras_teste": int(len(teste)),
        "proporcao_alta_demanda_teste": round(float(y_test.mean()), 4),
        "balanceamento_smote_nc": {
            "variavel_categorica": cat_cols,
            "contagens_treino_original": {str(i): int(n) for i, n in enumerate(contagens)},
            "contagens_treino_balanceado": {str(i): int(n) for i, n in enumerate(contagens_balanceadas)},
            "k_vizinhos": k_vizinhos,
            "amostras_teste_sinteticas": 0,
        },
        "shap": {
            "modelo_explicado": melhor,
            "metodo": "Permutation SHAP sobre a classe alta demanda, com CNES one-hot agregado",
            "saida_explicada": tipo_saida_shap,
            "amostras_explicadas_teste": int(len(amostras_exp)),
            "importancia_media_abs": shap_importancias,
            "valores_por_amostra": {
                feature: np.round(valores, 6).tolist()
                for feature, valores in valores_por_feature.items()
            },
        },
        "modelos": resultados_modelos,
        "importancia_variaveis": shap_importancias,
    }

    pasta_saida.mkdir(parents=True, exist_ok=True)
    json_destino = pasta_saida / "metricas_classificacao.json"
    json_destino.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")

    graficos = gerar_graficos_classificacao_demanda(relatorio, pasta_saida / "graficos")
    print(f"Modelo vencedor (maior F1): {melhor} (F1 = {resultados_modelos[melhor]['f1']:.3f})")
    print(f"Limiar de alta demanda: > {limiar:.1f} notificações/semana")
    print("Gráficos definitivos salvos em:")
    for g in graficos:
        print(f" - {g}")

    return relatorio


def _pontuacao_classe_positiva(estimador, valores: np.ndarray) -> np.ndarray:
    """Retorna probabilidade ou margem positiva para ROC e explicação SHAP."""
    if hasattr(estimador, "predict_proba"):
        return estimador.predict_proba(valores)[:, 1]
    return np.asarray(estimador.decision_function(valores)).reshape(-1)


if __name__ == "__main__":
    executar_classificacao()
