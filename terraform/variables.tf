variable "project_id" {
  description = "Identifiant du projet GCP"
  type        = string
}

variable "region" {
  type    = string
  default = "europe-west1"
}

variable "location" {
  description = "Emplacement du bucket et des datasets (identique à BQ_LOCATION)"
  type        = string
  default     = "EU"
}
