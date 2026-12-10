"""Evalua el motor LLM sobre las 1.000 filas de data/sample_1000.csv en paralelo."""

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import urllib.request
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, f1_score

SAMPLE_PATH = "data/sample_1000.csv"
OUT_PATH = "data/predictions_llm_v2.csv"
URL = os.environ.get("MODEL_URL", "http://localhost:18081/predict")
WORKERS = int(os.environ.get("WORKERS", "4"))


def _predict_one(cve_id: str, description: str) -> tuple[str, str]:
    """Envia un CVE al endpoint /predict con engine=llm."""
    payload = json.dumps(
        [{"cve_id": cve_id, "description": description, "engine": "llm"}]
    ).encode()
    req = urllib.request.Request(
        URL, data=payload, headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            pred = json.loads(resp.read().decode())[0]["severity"]
    except Exception:
        pred = "UNKNOWN"
    return cve_id, pred


def main() -> None:
    """Ejecuta prediccion paralela con checkpoint cada 20 filas."""
    df = pd.read_csv(SAMPLE_PATH)
    done: dict[str, str] = {}
    if os.path.exists(OUT_PATH):
        prev = pd.read_csv(OUT_PATH)
        done = dict(zip(prev["CVE-ID"], prev["PREDICTION"]))
        print(f"Retomando desde checkpoint: {len(done)}/{len(df)} ya procesados.")

    pending = [
        (r["CVE-ID"], r["DESCRIPTION"])
        for _, r in df.iterrows()
        if r["CVE-ID"] not in done
    ]
    rows = list(done.items())

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(_predict_one, cid, desc) for cid, desc in pending]
        for fut in as_completed(futures):
            rows.append(fut.result())
            if len(rows) % 20 == 0 or len(rows) == len(df):
                pd.DataFrame(rows, columns=["CVE-ID", "PREDICTION"]).to_csv(
                    OUT_PATH, index=False
                )
                print(f"Progreso: {len(rows)}/{len(df)}")

    out_df = pd.read_csv(OUT_PATH)
    merged = df.merge(out_df, on="CVE-ID")
    print(f"\nAccuracy: {accuracy_score(merged['SEVERITY'], merged['PREDICTION']):.4f}")
    print(
        f"Macro F1: {f1_score(merged['SEVERITY'], merged['PREDICTION'], average='macro', zero_division=0):.4f}"
    )
    print(
        classification_report(
            merged["SEVERITY"], merged["PREDICTION"], zero_division=0
        )
    )


if __name__ == "__main__":
    main()
