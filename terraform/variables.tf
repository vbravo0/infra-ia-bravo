variable "project_id" {
  description = "ID del proyecto en Google Cloud"
  type        = string
  default     = "unlu-ia-bravo"
}

variable "region" {
  description = "Region de GCP para los recursos"
  type        = string
  default     = "us-central1"
}

variable "zone" {
  description = "Zona de GCP para el cluster GKE zonal (1-3 nodos totales)"
  type        = string
  default     = "us-central1-a"
}

variable "cluster_name" {
  description = "Nombre del cluster de GKE"
  type        = string
  default     = "cve-cluster"
}

variable "models_bucket_name" {
  description = "Nombre del bucket de Cloud Storage para almacenar los modelos versionados"
  type        = string
  default     = "unlu-ia-bravo-models"
}
