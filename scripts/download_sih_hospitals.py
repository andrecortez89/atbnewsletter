#!/usr/bin/env python3
"""Download Brazilian hospital admissions data from SIH using PySUS.

This script downloads data for a given state (UF) and year/month range from
DATASUS SIH (Hospital Information System) using the :mod:`pysus` package. The
raw DBF files are converted to a single CSV file for convenience.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable, List

import pandas as pd

try:
    from pysus.online_data.sih import SIH
except ImportError as exc:  # pragma: no cover - defensive guard for missing dependency
    raise SystemExit(
        "pysus must be installed to run this script. Install it with 'pip install pysus'."
    ) from exc


def expand_months(months: Iterable[int]) -> List[int]:
    """Validate and sort the list of months supplied by the user."""
    clean_months = sorted({int(m) for m in months})
    for month in clean_months:
        if month < 1 or month > 12:
            raise ValueError(f"Month must be between 1 and 12 (received {month}).")
    return clean_months


def fetch_sih_data(uf: str, year: int, months: Iterable[int]) -> pd.DataFrame:
    """Download SIH hospital admission data for a state/year/month selection."""
    service = SIH()
    frames: List[pd.DataFrame] = []

    for month in expand_months(months):
        print(f"Downloading SIH data for UF={uf}, year={year}, month={month:02d}…")
        # SIH datasets are organised by competence (year-month) and state.
        # The PySUS helper downloads, unzips and parses the DBF file into a
        # pandas DataFrame.
        frame = service.download(state=uf, year=year, month=month, group="RD")
        frame["UF"] = uf
        frame["ANO"] = year
        frame["MES"] = month
        frames.append(frame)

    if not frames:
        raise RuntimeError("No data was downloaded. Check the input parameters.")

    return pd.concat(frames, ignore_index=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Download Brazilian hospital admissions data from the SIH (DATASUS) "
            "service using PySUS and store it as CSV."
        )
    )
    parser.add_argument("uf", help="Two-letter state code (e.g. SP, RJ, BA).")
    parser.add_argument("year", type=int, help="Year of competence to download (e.g. 2023).")
    parser.add_argument(
        "months",
        nargs="+",
        type=int,
        help="One or more months of the year to download (1-12).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("sih_hospitals.csv"),
        help="Path to the output CSV file (default: sih_hospitals.csv).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data = fetch_sih_data(args.uf.upper(), args.year, args.months)
    print(f"Saving {len(data):,} records to {args.output}…")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(args.output, index=False)
    print("Done.")


if __name__ == "__main__":
    main()
