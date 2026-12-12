# `terraform/` -- Infraestructura en GCP (OpenTofu)

Aprovisiona los recursos base en Google Cloud (`unlu-ia-bravo`, región `us-central1`).

## Archivos

- `main.tf`: Proveedor Google y configuración base.
- `variables.tf`: `project_id` (`unlu-ia-bravo`), `region` (`us-central1`), `cluster_name` (`cve-cluster`), `models_bucket_name` (`unlu-ia-bravo-models`).
- `gke.tf`: Clúster GKE `cve-cluster` con autoscaling de `1` a `3` nodos `e2-standard-4` (4 vCPU, 16 GB RAM).
- `storage.tf`: Bucket GCS `unlu-ia-bravo-models` y repositorio Artifact Registry `cve-repo`.
- `outputs.tf`: Outputs de conexión (`get_credentials_command`, `models_bucket_url`, `artifact_registry_repo`).

## Comandos

```bash
cd terraform
tofu init
tofu apply -auto-approve

# Al finalizar pruebas, vaciar bucket y destruir infraestructura para evitar costos:
gcloud storage rm -r gs://unlu-ia-bravo-models/**
tofu destroy -auto-approve
```
