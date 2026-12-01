import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


def parse_shorthand_number(value):
    #valores como '73.1k', '1.2m' o '847' seran tipo float; '--' pasa a NaN.
    if pd.isna(value):
        return np.nan
    s = str(value).strip().lower()
    if s in ("", "--", "nan", "none"):
        return np.nan

    multiplier = 1.0
    if s.endswith("k"):
        multiplier = 1_000.0
        s = s[:-1]
    elif s.endswith("m"):
        multiplier = 1_000_000.0
        s = s[:-1]

    try:
        return float(s) * multiplier
    except ValueError:
        return np.nan


def assign_rating_tier(rating):
    #Se agrupa la clasificacion numerica en tres categorias
    if rating < 3.7:
        return "Baja (<3.7)"
    elif rating <= 4.0:
        return "Media (3.7-4.0)"
    else:
        return "Alta (>4.0)"


def main():
    #Carga del dataset
    df = pd.read_csv("companies.csv")

    num_cols = [
        "Total_reviews",
        "Avg_salary",
        "Interviews_taken",
        "Total_jobs_available",
        "Total_benefits",
    ]

    #Limpiamps columnas numéricas y creamos la variable objetivo
    for col in num_cols:
        df[col] = df[col].apply(parse_shorthand_number)

    df = df.dropna(subset=["Ratings"]).copy()
    df["Rating_tier"] = df["Ratings"].apply(assign_rating_tier)

    X = df[num_cols]
    y = df["Rating_tier"]

    #Dividir en entrenamiento y prueba (80% / 20%)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    #Buscar el mejor valor de k entre 3 y 25 (impares)
    best_k = 5
    best_score = -1.0

    for k in range(3, 26, 2):
        pipeline = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("knn", KNeighborsClassifier(n_neighbors=k, weights="distance", metric="minkowski", p=2)),
        ])
        pipeline.fit(X_train, y_train)
        acc = accuracy_score(y_test, pipeline.predict(X_test))
        if acc > best_score:
            best_score = acc
            best_k = k

    print(f"Mejor k encontrado: {best_k} (Accuracy en prueba: {best_score:.4f})\n")

    #Entrenar el modelo final con el mejor k
    best_model = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("knn", KNeighborsClassifier(n_neighbors=best_k, weights="distance", metric="minkowski", p=2)),
    ])
    best_model.fit(X_train, y_train)

    y_pred = best_model.predict(X_test)
    print("Matriz de confusión:")
    print(confusion_matrix(y_test, y_pred, labels=["Baja (<3.7)", "Media (3.7-4.0)", "Alta (>4.0)"]))
    print("\nReporte de clasificación:")
    print(classification_report(y_test, y_pred))

    #Un Ejemplo de predicción para una empresa nueva
    nueva_empresa = pd.DataFrame([{
        "Total_reviews": 15000,
        "Avg_salary": 250000,
        "Interviews_taken": 1200,
        "Total_jobs_available": 350,
        "Total_benefits": 2000,
    }])

    pred_clase = best_model.predict(nueva_empresa)[0]
    pred_probs = best_model.predict_proba(nueva_empresa)[0]
    clases = best_model.named_steps["knn"].classes_

    print("Predicción para empresa de ejemplo:")
    print(f"  Categoría estimada: {pred_clase}")
    for c, p in zip(clases, pred_probs):
        print(f"  Probabilidad {c}: {p:.2%}")


if __name__ == "__main__":
    main()