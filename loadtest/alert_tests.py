"""Script parametrizado y reproducible para pruebas paulatinas de alertas MLOps.

Precondición: La API del modelo debe estar accesible en URL (por defecto http://localhost:8081).
"""

import argparse
import json
import time
import urllib.request


def post_json(base_url: str, path: str, payload: dict | list) -> dict | list:
    """Envía un POST JSON y retorna la respuesta decodificada."""
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_low_confidence(base_url: str, engine: str) -> None:
    """Inyecta 12 predicciones ambiguas en 6 pasos de 10s (umbral alerta: > 5 en 2m)."""
    for step in range(6):
        batch = [
            {
                "cve_id": f"CVE-2024-TEST-LOW-{engine}-{step}-{j}",
                "description": "a vulnerable software component with minor flaw",
                "engine": engine,
            }
            for j in range(2)
        ]
        post_json(base_url, "/predict", batch)
        print(
            f"[low_confidence:{engine}] paso {step + 1}/6 (acum={2 * (step + 1)})",
            flush=True,
        )
        if step < 5:
            time.sleep(10)


def run_feedback_drift(base_url: str, engine: str) -> None:
    """Inyecta 4 predicciones no críticas + feedback CRITICAL en 4 pasos de 10s (umbral: > 2 en 2m)."""
    for step in range(4):
        cve_id = f"CVE-2024-TEST-DRIFT-{engine}-{step}"
        res = post_json(
            base_url,
            "/predict",
            [
                {
                    "cve_id": cve_id,
                    "description": "Minor reflected cross-site scripting (XSS) in search query parameter requires user interaction.",
                    "engine": engine,
                }
            ],
        )
        pred_sev = res[0]["severity"]
        post_json(
            base_url,
            "/feedback",
            {
                "cve_id": cve_id,
                "actual_severity": "CRITICAL",
                "notes": f"Alert drift test ({engine})",
            },
        )
        print(
            f"[feedback:{engine}] paso {step + 1}/4 pred={pred_sev} -> actual=CRITICAL",
            flush=True,
        )
        if step < 3:
            time.sleep(10)


def run_critical_burst(base_url: str, engine: str) -> None:
    """Inyecta 24 predicciones CRITICAL en 6 pasos de 10s (umbral alerta: > 15 en 2m)."""
    for step in range(6):
        batch = [
            {
                "cve_id": f"CVE-2024-TEST-CRIT-{engine}-{step}-{j}",
                "description": "Buffer overflow vulnerability in authentication handler allows remote command execution.",
                "engine": engine,
            }
            for j in range(4)
        ]
        res = post_json(base_url, "/predict", batch)
        sevs = [r["severity"] for r in res]
        print(
            f"[critical:{engine}] paso {step + 1}/6 (acum={4 * (step + 1)}) sevs={sevs}",
            flush=True,
        )
        if step < 5:
            time.sleep(10)


TESTS = {
    "low_confidence": run_low_confidence,
    "feedback": run_feedback_drift,
    "critical": run_critical_burst,
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Pruebas reproducibles de alertas MLOps"
    )
    parser.add_argument("--url", default="http://localhost:8081")
    parser.add_argument("--engine", choices=["tfidf", "llm"], required=True)
    parser.add_argument("--test", choices=list(TESTS.keys()), required=True)
    args = parser.parse_args()
    TESTS[args.test](args.url, args.engine)


if __name__ == "__main__":
    main()
