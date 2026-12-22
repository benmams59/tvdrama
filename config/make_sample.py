"""Génère un échantillon FICTIF (même schéma qu'IMDb) et le charge dans DuckDB."""
import gzip
import os
import random
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("DATA_DIR", str(ROOT / "data" / "sample"))
sys.path.insert(0, str(ROOT / "orchestration" / "scripts"))
import ingest  # noqa: E402


def write(table, rows):
    path = ingest.DATA_DIR / "raw" / f"{table.replace('_', '.')}.tsv.gz"
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write("\t".join(ingest.SCHEMAS[table]) + "\n")
        for row in rows:
            f.write("\t".join("\\N" if v is None else str(v) for v in row) + "\n")
    return path


def main():
    rnd = random.Random(42)
    basics, episodes, ratings = [], [], []
    for s in range(1, 201):
        sid, year = f"tt{s:07d}", rnd.randint(1980, 2022)
        genre = rnd.choice(["Drama", "Crime,Drama", "Drama,Romance", "Comedy,Drama"])
        basics.append((sid, "tvSeries", f"Série fictive {s}", f"Série fictive {s}",
                       0, year, None, 45, genre))
        for e in range(1, rnd.randint(8, 60)):
            eid = f"tt9{s:03d}{e:03d}"
            basics.append((eid, "tvEpisode", f"Épisode {e}", f"Épisode {e}",
                           0, min(year + e // 12, 2026), None, 45, genre))
            episodes.append((eid, sid, 1 + e // 12, e))
            if rnd.random() < 0.7:
                ratings.append((eid, round(rnd.uniform(5, 9.5), 1), rnd.randint(5, 5000)))

    db = os.getenv("DUCKDB_PATH", str(ROOT / "data" / "local.duckdb"))
    Path(db).parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(db) as con:
        con.execute("create schema if not exists tvdrama_raw")
        for table, rows in [("title_basics", basics), ("title_episode", episodes),
                            ("title_ratings", ratings)]:
            parquet = ingest.to_parquet(table, write(table, rows))
            con.execute(f"create or replace table tvdrama_raw.{table} as "
                        "select * from read_parquet(?)", [str(parquet)])
    print("Échantillon fictif chargé dans", db)


if __name__ == "__main__":
    main()
