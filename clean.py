"""Clean Zippto orders and write delivered orders and refunds to Parquet.

Install the runtime dependencies with: python -m pip install pandas pyarrow
Run from the repository root with: python clean.py
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd


DATA_DIR = Path(__file__).resolve().parent / "data"
ORDERS_FILE = DATA_DIR / "orders.csv"
DELIVERED_FILE = DATA_DIR / "cleaned_orders.parquet"
REFUNDS_FILE = DATA_DIR / "refunds.parquet"
IST = ZoneInfo("Asia/Kolkata")
CANONICAL_CITIES = {"bengaluru": "Bengaluru", "mumbai": "Mumbai",
                    "gurugram": "Gurugram", "hyderabad": "Hyderabad",    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "bombay": "Mumbai",
    "gurgaon": "Gurugram",
    "hyd": "Hyderabad",}


def report(step: str, before: int, after: int) -> None:
    print(f"{step}: {before:,} -> {after:,} rows (removed {before - after:,})")


def to_ist(value: str) -> datetime:
    """Interpret offset-aware values as instants and naive values as IST."""
    parsed = pd.Timestamp(value)
    if pd.isna(parsed):
        raise ValueError(f"Invalid created_at timestamp: {value!r}")
    if parsed.tzinfo is None:
        return parsed.to_pydatetime().replace(tzinfo=IST)
    return parsed.tz_convert(IST).to_pydatetime()


def main() -> None:
    if not ORDERS_FILE.exists():
        raise FileNotFoundError(f"Missing input file: {ORDERS_FILE}")

    df = pd.read_csv(ORDERS_FILE, dtype={"order_id": "string", "city": "string"})
    print(f"Raw input: {len(df):,} rows")
    required = {"order_id", "city", "created_at", "status", "is_test"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"orders.csv is missing required columns: {sorted(missing)}")
    if df["order_id"].isna().any():
        raise ValueError("Found rows with missing order_id")

    n = len(df)
    df["created_at"] = df["created_at"].map(to_ist)
    if df["created_at"].isna().any():
        raise ValueError("Timestamp conversion produced missing values")
    report("Convert timestamps to IST", n, len(df))

    n = len(df)
    city_key = df["city"].str.strip().str.casefold()
    unknown = sorted(city_key[~city_key.isin(CANONICAL_CITIES)].dropna().unique().tolist())
    if unknown or city_key.isna().any():
        raise ValueError(f"Unrecognized or missing city values: {unknown}")
    df["city"] = city_key.map(CANONICAL_CITIES)
    report("Standardize city names", n, len(df))

    utc = pd.read_csv(ORDERS_FILE, usecols=["created_at"])["created_at"].str.endswith("Z").sum()
    print(f"Raw UTC-stamped rows: {utc:,}")

    n = len(df)
    df = df.drop_duplicates(subset="order_id", keep="first").copy()
    report("Remove duplicate order IDs (keep first row)", n, len(df))
    if df["order_id"].duplicated().any():
        raise AssertionError("Duplicate order IDs remain after deduplication")

    n = len(df)
    test_values = df["is_test"].astype("string").str.strip().str.casefold()
    if not test_values.isin({"true", "false", "1", "0"}).all():
        raise ValueError("is_test contains values other than true/false or 1/0")
    is_test = test_values.isin({"true", "1"})
    df = df.loc[~is_test].copy()
    report("Remove test orders", n, len(df))

    n = len(df)
    statuses = df["status"].astype("string").str.strip().str.upper()
    refunds = df.loc[statuses.eq("REFUNDED")].copy()
    delivered = df.loc[statuses.eq("DELIVERED")].copy()
    cancelled = statuses.eq("CANCELLED").sum()
    other = ~statuses.isin({"REFUNDED", "DELIVERED", "CANCELLED"})
    print(f"Split by status: {n:,} -> {len(delivered):,} delivered + "
          f"{len(refunds):,} refunds + {cancelled:,} cancelled")
    if other.any():
        bad = sorted(statuses[other].dropna().unique().tolist())
        raise ValueError(f"Unexpected non-test order statuses: {bad}")

    for label, frame in (("delivered orders", delivered), ("refunds", refunds)):
        if frame["order_id"].isna().any():
            raise AssertionError(f"{label} contain missing order IDs")
        if not frame["created_at"].map(lambda x: x.tzinfo is not None and x.utcoffset().total_seconds() == 19800).all():
            raise AssertionError(f"{label} contain timestamps not represented in IST")
    if not refunds["status"].astype("string").str.strip().str.upper().eq("REFUNDED").all():
        raise AssertionError("Refund output contains a non-refund row")

    delivered.to_parquet(DELIVERED_FILE, index=False, engine="pyarrow")
    refunds.to_parquet(REFUNDS_FILE, index=False, engine="pyarrow")
    print(f"Saved {len(delivered):,} delivered rows to {DELIVERED_FILE}")
    print(f"Saved {len(refunds):,} refund rows to {REFUNDS_FILE}")


if __name__ == "__main__":
    main()
