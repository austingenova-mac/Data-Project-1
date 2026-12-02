"""ETL pipeline: tally Palmer Penguins by island and species.

Extract  -> read the raw penguins CSV
Transform -> fix data types, reject invalid/missing rows, count by island + species
Load     -> write the summary CSV to the output folder
"""

import argparse
import time
from pathlib import Path

import pandas as pd

MEASUREMENT_COLUMNS = [
    "bill_length_mm",
    "bill_depth_mm",
    "flipper_length_mm",
    "body_mass_g",
]
VALID_SPECIES = {"Adelie", "Chinstrap", "Gentoo"}
VALID_ISLANDS = {"Biscoe", "Dream", "Torgersen"}


def extract(path):
    """Read the raw CSV. The dataset writes missing values as 'NA'."""
    return pd.read_csv(path, na_values=["NA", ""])


def transform(df):
    """Clean the data and count penguins per island and species.

    Returns (summary, rejected_count).
    """
    df = df.copy()

    # 1. Fix data types: measurements become numbers. Anything that isn't
    #    a number (e.g. "abc") becomes NaN so it's caught below.
    for col in MEASUREMENT_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Tidy text columns so " Dream " and "Dream" count as the same island.
    df["species"] = df["species"].astype("string").str.strip()
    df["island"] = df["island"].astype("string").str.strip()

    # 2. Reject invalid rows: missing measurements, or unknown species/island.
    valid = (
        df[MEASUREMENT_COLUMNS].notna().all(axis=1)
        & df["species"].isin(VALID_SPECIES)
        & df["island"].isin(VALID_ISLANDS)
    )
    rejected_count = int((~valid).sum())
    clean = df[valid]

    # 3. Tally: one row per island + species combination.
    summary = (
        clean.groupby(["island", "species"])
        .size()
        .reset_index(name="count")
        .sort_values(["island", "species"])
        .reset_index(drop=True)
    )
    return summary, rejected_count


def load(summary, path):
    """Write the summary to CSV, creating the output folder if needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(path, index=False)
    return path


def run_pipeline(input_path, output_path):
    """Run extract -> transform -> load and return run metrics."""
    start = time.perf_counter()
    raw = extract(input_path)
    summary, rejected = transform(raw)
    load(summary, output_path)
    return {
        "records_read": len(raw),
        "records_rejected": rejected,
        "rows_written": len(summary),
        "elapsed_seconds": round(time.perf_counter() - start, 3),
    }


def main():
    parser = argparse.ArgumentParser(description="Penguin tally ETL pipeline")
    parser.add_argument("--input", default="data/penguins.csv")
    parser.add_argument("--output", default="output/penguin_counts.csv")
    args = parser.parse_args()

    metrics = run_pipeline(args.input, args.output)
    print(f"Pipeline finished -> {args.output}")
    for name, value in metrics.items():
        print(f"  {name}: {value}")


if __name__ == "__main__":
    main()
