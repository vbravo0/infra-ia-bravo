# CVE Severity Classifier — Trabajo Final

Repositorio oficial del **Trabajo Final** de la materia **Infraestructura Tecnológica para Inteligencia Artificial (2026)**, **Diplomatura de Posgrado en Desarrollo de Soluciones de Inteligencia Artificial Generativa en la Nube** (**Universidad Nacional de Luján**).

- **Autor:** Víctor Manuel Bravo Arroyo
- **Objetivo:** Diseñar, desplegar y evaluar en Google Kubernetes Engine (GKE) una API FastAPI para clasificar severidad de vulnerabilidades CVE (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) bajo CVSS v3.1, comparando un clasificador supervisado (`TF-IDF + LogisticRegression`) frente a un LLM ejecutado en CPU (`qwen2.5:1.5b` en `ollama`).

---

## Estructura del Repositorio

| Ruta | Qué contiene |
|---|---|
| [`model/`](model/README.md) | API FastAPI (`api/`, `domain/`, `adapters/`), entrenamiento (`train.py`), evaluación (`eval/`), prompt (`prompts/system_prompt.txt`) y tests (`tests/`). |
| [`helm/`](helm/README.md) | Chart `helm/charts/model` con `deployment`, `service`, `hpa`, `ollama` (+ PV) y `postgres`. |
| [`terraform/`](terraform/README.md) | Infraestructura en GCP con OpenTofu: GKE `cve-cluster` (`us-central1`, `1–3` nodos `e2-standard-4`), GCS y Artifact Registry. |
| [`loadtest/`](loadtest/README.md) | Scripts de evaluación sobre 1.000 CVEs (`eval_llm_1000.py`), carga con `k6`, barrido de matriz y pruebas de alertas. |
| [`db/schema.sql`](db/schema.sql) | Esquema PostgreSQL 16 (`history` y `feedback_events`). |
| [`data/`](data/) | Muestra estratificada `sample_1000.csv` y notebook `generar_sample_1000.ipynb`. |
| [`observability/`](observability/) | `ServiceMonitor`, reglas de alerta y dashboards JSON de Grafana. |
| [`.github/workflows/`](.github/workflows/) | Pipelines CI/CD en GitHub Actions con autenticación OIDC hacia GCP. |
| [`Makefile`](Makefile) / `docker-compose*.yml` | Atajos para tests aislados, entrenamiento y despliegue local. |

---

## Resultados Medidos en GKE (`us-central1`, `e2-standard-4`)

| Motor | Split Test (200 CVEs) | Ráfaga `k6` (35 VUs, HPA 2--8) | Matriz Fija (1--10 VUs) |
|---|---|---|---|
| `TF-IDF + LogisticRegression` | `Accuracy = 0.6300`, `Macro F1 = 0.5827` (`0.8874` train) | `28.99 req/s`, `p95 = 2.05 s`, HPA `2 -> 8` | `31–37 req/s`, `p95 = 39–502 ms`, `0%` errores |
| `qwen2.5:1.5b` (`ollama`, `prompt_hash = 9e283f04`) | `Accuracy = 0.2900`, `Macro F1 = 0.1925` | `1.58 req/s`, `p95 = 60 s` (`10.86%` timeouts) | `~2.0 req/s`, `p95` hasta `4.94 s` (`19.64 s` cold start) |

---

## Comandos Principales

### 1. Tests y Calidad (Local en Docker)
```bash
make test          # Tests unitarios y evaluación estadística en Docker
make test-eval     # Suite de evaluación y significancia (REQ-08, REQ-09)
make eval-tfidf    # Quality Gate TF-IDF (exige Macro F1 >= 0.60)
```

### 2. Entrenamiento Local (Docker)
```bash
make train         # Entrena TF-IDF + LogisticRegression -> models/vYYYYMMDD_HHMMSS/
```

### 3. Despliegue Reproducible en GKE
```bash
cd terraform && tofu init && tofu apply -auto-approve
gcloud container clusters get-credentials cve-cluster --region us-central1 --project unlu-ia-bravo

IMAGE_TAG=$(git rev-parse HEAD)
docker build -f model/Dockerfile -t us-central1-docker.pkg.dev/unlu-ia-bravo/cve-repo/model:${IMAGE_TAG} .
docker push us-central1-docker.pkg.dev/unlu-ia-bravo/cve-repo/model:${IMAGE_TAG}

helm upgrade --install model ./helm/charts/model \
  -f ./helm/charts/model/values.yaml \
  --set image.repository="us-central1-docker.pkg.dev/unlu-ia-bravo/cve-repo/model" \
  --set image.tag="${IMAGE_TAG}" \
  --wait

kubectl exec -it deployment/ollama -- ollama pull qwen2.5:1.5b
```
