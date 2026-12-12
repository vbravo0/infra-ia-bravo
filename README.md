# CVE Severity Classifier — Trabajo Final

Repositorio oficial del **Trabajo Final** de la materia **Infraestructura Tecnológica para Inteligencia Artificial (2026)**, **Diplomatura de Posgrado en Desarrollo de Soluciones de Inteligencia Artificial Generativa en la Nube** (**Universidad Nacional de Luján**).

- **Autor:** Víctor Manuel Bravo Arroyo
- **Objetivo:** Diseñar, desplegar y evaluar en Google Kubernetes Engine (GKE) una API FastAPI para clasificar severidad de vulnerabilidades CVE (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`) bajo CVSS v3.1, comparando un clasificador supervisado (`TF-IDF + LogisticRegression`) frente a un LLM ejecutado en CPU (`qwen2.5:1.5b` en `ollama`).

---

## Estructura del Repositorio

```text
infra-ia-bravo/
├── .github/workflows/           # Pipelines CI/CD en GitHub Actions (autenticación OIDC hacia GCP)
├── data/
│   ├── generar_sample_1000.ipynb # Construcción de la muestra estratificada de evaluación
│   └── sample_1000.csv          # Muestra fija de 1.000 CVEs etiquetados (NVD)
├── db/
│   └── schema.sql               # Esquema PostgreSQL 16 (tablas history y feedback_events)
├── helm/                        # Charts Kubernetes (ver helm/README.md)
│   ├── README.md
│   └── charts/model/            # Deployment, Service, HPA, Ollama + PV y PostgreSQL
├── loadtest/                    # Pruebas de carga, calidad LLM y alertas (ver loadtest/README.md)
│   ├── README.md
│   ├── alert_tests.py           # Inyección de eventos para alertas MLOps en Grafana
│   ├── eval_llm_1000.py         # Evaluación paralela de 1.000 CVEs contra /predict (llm)
│   ├── k6-job.yaml              # Job Kubernetes para correr k6 dentro del clúster
│   ├── k6-script.js             # Escenarios k6: ráfaga con HPA (35 VUs) y VUs fijos
│   └── run-matrix.sh            # Barrido automático de matriz réplicas x concurrencia
├── model/                       # Aplicación FastAPI, entrenamiento y tests (ver model/README.md)
│   ├── README.md
│   ├── api/                     # Rutas HTTP (/predict, /feedback, /history, /healthz, /metrics)
│   ├── domain/                  # Casos de uso, esquemas y contratos (SeverityPredictor, CveRepository)
│   ├── adapters/                # Implementaciones (TF-IDF, Ollama, PostgreSQL, Prometheus, Prompt)
│   ├── eval/                    # Quality Gate (evaluate.py), predicción batch y McNemar/Bootstrap
│   ├── prompts/                 # System prompt activo (system_prompt.txt, prompt_hash = 9e283f04)
│   ├── templates/               # Interfaz web mínima de consulta
│   ├── tests/                   # Suite pytest (unitarios, contrato y evaluación estadística)
│   ├── train.py                 # Entrenamiento TF-IDF + LogisticRegression versionado por Git SHA
│   ├── Dockerfile               # Imagen de producción de la API
│   └── Dockerfile.test          # Imagen aislada para tests y entrenamiento
├── observability/
│   ├── dashboards/              # Dashboards JSON exportados de Grafana
│   ├── kube-prometheus-stack-values.yaml # Configuración del stack Prometheus/Grafana
│   └── servicemonitors.yaml     # ServiceMonitor y reglas de alertas MLOps
├── terraform/                   # Infraestructura como código en GCP con OpenTofu (ver terraform/README.md)
│   ├── README.md
│   ├── main.tf                  # Proveedor Google
│   ├── variables.tf             # Variables (project_id, region, cluster_name, models_bucket_name)
│   ├── gke.tf                   # Clúster GKE cve-cluster (1-3 nodos e2-standard-4 en us-central1)
│   ├── storage.tf               # Bucket GCS unlu-ia-bravo-models y Artifact Registry cve-repo
│   └── outputs.tf               # Comandos y URLs de salida
├── docker-compose.unit.yml      # Entorno aislado de tests unitarios y entrenamiento
├── docker-compose.integration.yml # Entorno de integración con Ollama y PostgreSQL
└── Makefile                     # Atajos de test, entrenamiento, build y despliegue local
```

Documentación por módulo: [`model/`](model/README.md) · [`helm/`](helm/README.md) · [`terraform/`](terraform/README.md) · [`loadtest/`](loadtest/README.md).

---

## Resultados Medidos en GKE (`us-central1`, `e2-standard-4`)

| Motor | Muestra (1.000 CVEs) | Ráfaga `k6` (35 VUs, HPA 2--8) | Matriz Fija (1--10 VUs) |
|---|---|---|---|
| `TF-IDF + LogisticRegression` | `Accuracy = 0.8700`, `Macro F1 = 0.8822` | `28.99 req/s`, `p95 = 2.05 s`, HPA `2 -> 8` | `31–37 req/s`, `p95 = 39–502 ms`, `0%` errores |
| `qwen2.5:1.5b` (`ollama`, `prompt_hash = 9e283f04`) | `Accuracy = 0.2350`, `Macro F1 = 0.1475` | `1.58 req/s`, `p95 = 60 s` (`10.86%` timeouts) | `~2.0 req/s`, `p95` hasta `4.94 s` (`19.64 s` cold start) |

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
