"""Ingestion IMDb : TSV.gz -> Parquet (Bronze) -> GCS -> BigQuery (raw).

Chaque étape écrase sa sortie : la relancer donne le même résultat (idempotence).
"""
import os
import sys
import urllib.request
from pathlib import Path

import pyarrow as pa
import pyarrow.csv as pv
import pyarrow.parquet as pq

BASE_URL = "https://datasets.imdbws.com"
DATA_DIR = Path(os.getenv("DATA_DIR", "data"))

SCHEMAS = {
    "title_basics": {
        "tconst": pa.string(), "titleType": pa.string(), "primaryTitle": pa.string(),
        "originalTitle": pa.string(), "isAdult": pa.int64(), "startYear": pa.int64(),
        "endYear": pa.int64(), "runtimeMinutes": pa.int64(), "genres": pa.string(),
    },
    "title_episode": {
        "tconst": pa.string(), "parentTconst": pa.string(),
        "seasonNumber": pa.int64(), "episodeNumber": pa.int64(),
    },
    "title_ratings": {
        "tconst": pa.string(), "averageRating": pa.float64(), "numVotes": pa.int64(),
    },
}


def download(table: str) -> Path:
    target = DATA_DIR / "raw" / f"{table.replace('_', '.')}.tsv.gz"
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(".part")
    urllib.request.urlretrieve(f"{BASE_URL}/{target.name}", tmp)
    tmp.replace(target)  # pas de fichier partiel en cas d'échec
    return target


def to_parquet(table: str, source: Path) -> Path:
    """Conversion par blocs pour limiter la mémoire."""
    types = SCHEMAS[table]
    target = DATA_DIR / "bronze" / f"{table}.parquet"
    target.parent.mkdir(parents=True, exist_ok=True)
    reader = pv.open_csv(
        source,
        read_options=pv.ReadOptions(block_size=16 * 1024 * 1024),
        parse_options=pv.ParseOptions(
            delimiter="\t", quote_char=False,
            invalid_row_handler=lambda row: "skip",
        ),
        convert_options=pv.ConvertOptions(
            column_types=types, include_columns=list(types),
            null_values=["\\N"], strings_can_be_null=True,
        ),
    )
    with pq.ParquetWriter(target, reader.schema, compression="snappy") as writer:
        for batch in reader:
            writer.write_batch(batch)
    return target


def extract(table: str) -> None:
    to_parquet(table, download(table))


def upload(table: str) -> None:
    from google.cloud import storage

    bucket = storage.Client().bucket(os.environ["GCS_BUCKET"])
    blob = bucket.blob(f"bronze/{table}.parquet", chunk_size=8 * 1024 * 1024)
    blob.upload_from_filename(DATA_DIR / "bronze" / f"{table}.parquet", timeout=600)


def load(table: str) -> None:
    from google.cloud import bigquery

    client = bigquery.Client(location=os.getenv("BQ_LOCATION", "EU"))
    uri = f"gs://{os.environ['GCS_BUCKET']}/bronze/{table}.parquet"
    destination = f"{os.environ['GCP_PROJECT_ID']}.{os.getenv('BQ_RAW_DATASET', 'tvdrama_raw')}.{table}"
    config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.PARQUET,
        write_disposition="WRITE_TRUNCATE",
    )
    client.load_table_from_uri(uri, destination, job_config=config).result()


if __name__ == "__main__":
    step, name = sys.argv[1], sys.argv[2]
    {"extract": extract, "upload": upload, "load": load}[step](name)
