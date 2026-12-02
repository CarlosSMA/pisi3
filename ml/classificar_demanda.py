"""Treina e compara classificadores para prever semanas de alta demanda por unidade."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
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
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC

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


def preparar_base_demanda_unidade(pasta_dados: Path, quantil_alta: float = 0.75) -> tuple[pd.DataFrame, pd.DataFrame, float]:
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

    # Limiar de alta demanda definido APENAS nas semanas positivas do treino
    positivos_treino = treino.loc[treino["alvo"] > 0, "alvo"]
    limiar = float(positivos_treino.quantile(quantil_alta))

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

    modelos = {
        "Regressão Logística": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=RANDOM_STATE
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=250, min_samples_leaf=2, class_weight="balanced",
            random_state=RANDOM_STATE, n_jobs=-1
        ),
        "SVM (RBF)": CalibratedClassifierCV(
            SVC(class_weight="balanced", random_state=RANDOM_STATE), ensemble=False
        ),
    }

    resultados_modelos = {}
    importancias_rf = {}

    y_train = treino["alvo_binario"].to_numpy()
    y_test = teste["alvo_binario"].to_numpy()

    for nome, estimador in modelos.items():
        pipe = Pipeline([("prep", preprocessador), ("clf", estimador)])
        pipe.fit(treino[feature_cols], y_train)

        y_pred = pipe.predict(teste[feature_cols])
        y_prob = pipe.predict_proba(teste[feature_cols])[:, 1]
        fpr, tpr, _ = roc_curve(y_test, y_prob)

        resultados_modelos[nome] = {
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
            "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
            "matriz_confusao": confusion_matrix(y_test, y_pred).tolist(),
            "curva_roc": {
                "fpr": np.round(fpr, 4).tolist(),
                "tpr": np.round(tpr, 4).tolist(),
            },
        }

        if nome == "Random Forest":
            # Soma as importâncias das colunas codificadas de unidade_saude em um único indicador
            nomes_trans = pipe.named_steps["prep"].get_feature_names_out()
            vals = pipe.named_steps["clf"].feature_importances_
            acumulado: dict[str, float] = {}
            for col_t, val in zip(nomes_trans, vals):
                chave = "unidade_saude" if col_t.startswith("cat__unidade_saude") else col_t.replace("num__", "")
                acumulado[chave] = acumulado.get(chave, 0.0) + float(val)
            importancias_rf = {k: round(v, 4) for k, v in acumulado.items()}

    melhor = max(resultados_modelos, key=lambda m: resultados_modelos[m]["f1"])

    relatorio = {
        "melhor_modelo": melhor,
        "limiar_alta_demanda": limiar,
        "criterio_limiar": "Quantil 0,75 das semanas positivas por unidade no treino",
        "amostras_treino": int(len(treino)),
        "amostras_teste": int(len(teste)),
        "proporcao_alta_demanda_teste": round(float(y_test.mean()), 4),
        "modelos": resultados_modelos,
        "importancia_variaveis": importancias_rf,
    }

    pasta_saida.mkdir(parents=True, exist_ok=True)
    json_destino = pasta_saida / "metricas_classificacao.json"
    json_destino.write_text(json.dumps(relatorio, ensure_ascii=False, indent=2), encoding="utf-8")

    graficos = gerar_graficos_classificacao_demanda(relatorio, pasta_saida / "graficos")
    print(f"Modelo vencedor (maior F1): {melhor} (F1 = {resultados_modelos[melhor]['f1']:.3f})")
    print(f"Limiar de alta demanda (> P75): > {limiar:.1f} notificações/semana")
    print("Gráficos definitivos salvos em:")
    for g in graficos:
        print(f" - {g}")

    return relatorio


if __name__ == "__main__":
    executar_classificacao()