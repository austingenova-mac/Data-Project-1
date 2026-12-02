"""Automated tests for the penguin ETL pipeline.

Each test uses a tiny hand-made CSV (written to a temporary folder) so the
expected answer is known exactly. Run with:  pytest -v
"""

import pandas as pd

from src.pipeline import extract, load, run_pipeline, transform

# Small fixed sample: 5 rows.
#  - 2 valid Adelie on Torgersen
#  - 1 valid Gentoo on Biscoe
#  - 1 Adelie on Dream with ALL measurements missing  -> should be rejected
#  - 1 Chinstrap on Dream with body mass "abc"         -> should be rejected
SAMPLE_CSV = """species,island,bill_length_mm,bill_depth_mm,flipper_length_mm,body_mass_g,sex,year
Adelie,Torgersen,39.1,18.7,181,3750,male,2007
Adelie,Torgersen,39.5,17.4,186,3800,female,2007
Gentoo,Biscoe,46.1,13.2,211,4500,female,2007
Adelie,Dream,NA,NA,NA,NA,NA,2007
Chinstrap,Dream,46.5,17.9,192,abc,female,2007
"""


def write_sample(tmp_path):
    path = tmp_path / "sample.csv"
    path.write_text(SAMPLE_CSV)
    return path


def test_extract_reads_all_rows_and_columns(tmp_path):
    """Extraction: the 5-row sample gives 5 records with the 8 expected fields."""
    df = extract(write_sample(tmp_path))

    assert len(df) == 5
    assert list(df.columns) == [
        "species", "island", "bill_length_mm", "bill_depth_mm",
        "flipper_length_mm", "body_mass_g", "sex", "year",
    ]
    assert df.loc[0, "species"] == "Adelie"
    assert df.loc[0, "island"] == "Torgersen"


def test_transform_counts_by_island_and_species(tmp_path):
    """Transformation: valid rows are tallied -> Biscoe/Gentoo 1, Torgersen/Adelie 2."""
    summary, _ = transform(extract(write_sample(tmp_path)))

    expected = pd.DataFrame({
        "island": ["Biscoe", "Torgersen"],
        "species": ["Gentoo", "Adelie"],
        "count": [1, 2],
    })
    assert summary.astype(str).equals(expected.astype(str))


def test_transform_rejects_missing_and_invalid_values(tmp_path):
    """Invalid/missing data: the all-NA row and the 'abc' row are both rejected."""
    summary, rejected = transform(extract(write_sample(tmp_path)))

    assert rejected == 2
    # Neither rejected penguin should show up in the tally.
    assert "Dream" not in summary["island"].tolist()


def test_load_writes_expected_file(tmp_path):
    """Loading: the saved CSV has the right columns and values."""
    summary = pd.DataFrame({
        "island": ["Biscoe"], "species": ["Gentoo"], "count": [3],
    })
    out_path = tmp_path / "nested" / "counts.csv"

    load(summary, out_path)

    saved = pd.read_csv(out_path)
    assert list(saved.columns) == ["island", "species", "count"]
    assert saved.loc[0, "island"] == "Biscoe"
    assert saved.loc[0, "species"] == "Gentoo"
    assert saved.loc[0, "count"] == 3


def test_full_pipeline_end_to_end(tmp_path):
    """Complete pipeline: sample in -> 2-row summary file out, with correct metrics."""
    out_path = tmp_path / "output" / "penguin_counts.csv"

    metrics = run_pipeline(write_sample(tmp_path), out_path)

    assert metrics["records_read"] == 5
    assert metrics["records_rejected"] == 2
    assert metrics["rows_written"] == 2

    saved = pd.read_csv(out_path)
    assert saved.to_dict("records") == [
        {"island": "Biscoe", "species": "Gentoo", "count": 1},
        {"island": "Torgersen", "species": "Adelie", "count": 2},
    ]
