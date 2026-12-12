# CVE Severity Classifier

Servicio FastAPI para clasificar severidad de vulnerabilidades CVE (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) bajo CVSS v3.1, comparando un clasificador supervisado (`TF-IDF + LogisticRegression`) frente a un LLM en CPU (`qwen2.5:1.5b` servido en `ollama`).

---

## Resultados Medidos en GKE (`us-central1`, `e2-standard-4`)

| Motor | Muestra (1.000 CVEs) | Ráfaga `k6` (35 VUs, HPA 2--8) | Matriz Fija (1--10 VUs) |
|---|---|---|---|
| `TF-IDF + LogisticRegression` | `Accuracy = 0.8700`, `Macro F1 = 0.8822` | `28.99 req/s`, `p95 = 2.05 s`, HPA `2 -> 8` | `31–37 req/s`, `p95 = 39–502 ms`, `0%` errores |
| `qwen2.5:1.5b` (`ollama`, `prompt_hash = 9e283f04`) | `Accuracy = 0.2350`, `Macro F1 = 0.1475` | `1.58 req/s`, `p95 = 60 s` (`10.86%` timeouts) | `~2.0 req/s`, `p95` hasta `4.94 s` (`19.64 s` cold start) |

---

## Entornos

| Entorno | Orquestador | Persistencia | Uso |
|---|---|---|---|
| **Test** | Docker Compose (`docker-compose.unit.yml`) | PostgreSQL 16 (`tmpfs`) / `FakeCveRepository` | Tests unitarios, de contrato y evaluación (`make test`) |
| **Local Dev** | `k3d` / `k3s` | Pod `postgres` + PVC local | Validación local de Helm, HPA y `ollama` (`make deploy`) |
| **Cloud** | GKE (`cve-cluster`, `1–3` nodos `e2-standard-4`) | GCS (`unlu-ia-bravo-models`), PV (`ollama`, `postgres`) | Despliegue inmutable con OpenTofu, Helm y GitHub Actions (OIDC) |

---

## Estructura del Repositorio

- [`model/`](model/README.md): API FastAPI (`api/`, `domain/`, `adapters/`), entrenamiento (`train.py`), evaluación (`eval/`), prompt (`prompts/system_prompt.txt`) y tests (`tests/`).
- [`db/schema.sql`](db/schema.sql): Esquema PostgreSQL para tablas `history` y `feedback_events`.
- [`helm/`](helm/README.md): Chart `helm/charts/model` (`deployment`, `service`, `hpa`, `ollama`, `postgres`).
- [`terraform/`](terraform/README.md): Infraestructura en GCP con OpenTofu (`gke.tf`, `storage.tf`, `variables.tf`, `outputs.tf`).
- [`loadtest/`](loadtest/README.md): Scripts de evaluación sobre 1.000 CVEs, carga con `k6`, barrido de matriz y disparo de alertas.
- [`observability/`](observability/): `ServiceMonitor` y reglas Prometheus/Grafana.

---

## Comandos Principales

### 1. Tests y Calidad
```bash
make test          # Tests unitarios y evaluación estadística en Docker
make test-eval     # Suite de evaluación y significancia (REQ-08, REQ-09)
make eval-tfidf    # Quality Gate TF-IDF (exige Macro F1 >= 0.60)
```

### 2. Entrenamiento Local (Docker)
```bash
make train         # Entrena TF-IDF + LogisticRegression -> models/vYYYYMMDD_HHMMSS/
```

### 3. Despliegue en GKE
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
