# `helm/` -- Chart de Kubernetes

Contiene el chart `helm/charts/model` para desplegar la API FastAPI, `ollama`, `postgres` y su HPA.

## Archivos Principales

- `charts/model/values.yaml`: Configuración base para GKE (HPA `min=2`, `max=8`, CPU target `60%`).
- `charts/model/values-k3s.yaml`: Sobrescritura para desarrollo local en `k3d`/`k3s` (`image.tag=local`, `pullPolicy: Never`).
- `charts/model/templates/`:
  - `deployment.yaml`, `service.yaml`, `hpa.yaml`: Pod `model` en puerto `8081` y autoescalado.
  - `ollama.yaml`: Deployment de `ollama` con volumen persistente para pesos de `qwen2.5:1.5b`.
  - `postgres.yaml` y `postgres-configmap.yaml`: PostgreSQL 16 con inicialización de `db/schema.sql`.

## Despliegue Inmutable en GKE

Siempre desplegar con el Git SHA completo (no usar `:latest`):

```bash
IMAGE_TAG=$(git rev-parse HEAD)
helm upgrade --install model ./helm/charts/model \
  -f ./helm/charts/model/values.yaml \
  --set image.repository="us-central1-docker.pkg.dev/unlu-ia-bravo/cve-repo/model" \
  --set image.tag="${IMAGE_TAG}" \
  --wait
```
