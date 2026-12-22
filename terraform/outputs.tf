output "bucket_name" {
  value = google_storage_bucket.lake.name
}

output "datasets" {
  value = [for d in google_bigquery_dataset.datasets : d.dataset_id]
}
