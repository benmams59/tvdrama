import gzip
import sys
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "orchestration" / "scripts"))
import ingest  # noqa: E402


def test_to_parquet_types_and_nulls(tmp_path, monkeypatch):
    monkeypatch.setattr(ingest, "DATA_DIR", tmp_path)
    source = tmp_path / "title.ratings.tsv.gz"
    with gzip.open(source, "wt") as f:
        f.write("tconst\taverageRating\tnumVotes\ntt1\t7.5\t10\ntt2\t\\N\t\\N\n")

    table = pq.read_table(ingest.to_parquet("title_ratings", source))

    assert table.to_pydict() == {
        "tconst": ["tt1", "tt2"],
        "averageRating": [7.5, None],
        "numVotes": [10, None],
    }
