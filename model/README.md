# `model/` -- API FastAPI, Entrenamiento y Evaluación

Servicio HTTP en puerto `8081` bajo arquitectura hexagonal (`domain/` separado de `adapters/`).

## Estructura

- `api/routes.py`: Endpoints `/healthz`, `/predict` (hasta 50 CVEs por request), `/history`, `/feedback` y `/metrics`.
- `domain/service.py`, `domain/schemas.py`, `domain/repository.py`: Casos de uso (`run_prediction`, `record_feedback`) y contratos `SeverityPredictor` / `CveRepository`.
- `adapters/ml_classifier.py`: Inferencia en memoria con `TF-IDF + LogisticRegression` (`model.joblib`, ~208 KB).
- `adapters/ollama_client.py` y `adapters/prompt_repo.py`: Carga `prompts/system_prompt.txt`, calcula `prompt_hash` (SHA256[:8]) y consulta `ollama`.
- `adapters/postgres_repo.py` y `adapters/metrics.py`: Auditoría en PostgreSQL 16 y métricas Prometheus.
- `train.py`: Entrena `TF-IDF + LogisticRegression` sobre `data/sample_1000.csv` y versiona en `models/vYYYYMMDD_HHMMSS/` con `metadata.json`.
- `eval/`: `predict.py`, `evaluate.py` (Quality Gate `Macro F1 >= 0.60`) y `compare.py` (McNemar y Bootstrap pareado).
- `tests/`: Pruebas unitarias (`tests/unit/`) y de evaluación (`tests/evaluation/`).

## Comandos

```bash
make test          # Ejecuta pytest en Docker (docker-compose.unit.yml)
make train         # Entrena modelo TF-IDF e inyecta GIT_SHA
make eval-tfidf    # Valida Quality Gate sobre data/predictions_tfidf.csv
```
