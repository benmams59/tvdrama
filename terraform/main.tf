terraform {
  required_version = ">= 1.5"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_storage_bucket" "lake" {
  name                        = "${var.project_id}-tvdrama-lake"
  location                    = var.location
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = true
}

resource "google_bigquery_dataset" "datasets" {
  for_each                   = toset(["tvdrama_raw", "tvdrama_analytics"])
  dataset_id                 = each.value
  location                   = var.location
  delete_contents_on_destroy = true
}
