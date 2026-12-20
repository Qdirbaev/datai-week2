"""T10: the pipeline.

    python -m shipfast.main --data data --out out --api-url http://localhost:8000 --api-key dev-key [--dsn ...]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from .api import ApiClient
from .cleaning import clean_shipments, load_reference, read_shipments
from .events import delivery_metrics, read_events
from .report import carrier_report


def write_csv(frame, path, **formats):
    table = frame.copy()
    for column in formats:
        spec = formats[column]
        values = []
        for value in frame[column]:
            if pd.isna(value):
                values.append("")
            else:
                values.append(format(value, spec))
        table[column] = values
    table.to_csv(path, index=False, encoding="utf-8", na_rep="")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--api-url", required=True)
    ap.add_argument("--api-key", required=True)
    ap.add_argument("--dsn", help="optional: also load the clean shipments into PostgreSQL")
    a = ap.parse_args(argv)
    data = Path(a.data)
    out = Path(a.out)
    carriers, cities = load_reference(data)
    raw = read_shipments(data / "shipments.csv")
    clean, rejects = clean_shipments(raw, carriers, cities)
    events, stats = read_events(data / "events")
    metrics = delivery_metrics(clean, events)
    client = ApiClient(a.api_url, a.api_key)
    report = carrier_report(clean, metrics, carriers, client.get_rate)
    customers = client.get_all_customers()
    if a.dsn:
        from .load import load_shipments
        load_shipments(clean, a.dsn)

    out.mkdir(parents=True, exist_ok=True)
    timestamp = "%Y-%m-%d %H:%M:%S"
    write_csv(clean, out / "clean_shipments.csv", created_at=timestamp, updated_at=timestamp,
              promised_date="%Y-%m-%d", cost=".2f", weight_kg=".3f")
    write_csv(rejects, out / "rejects.csv")
    # Write true and false as text
    time_values = []
    for value in metrics["on_time"]:
        if pd.isna(value):
            time_values.append(None)
        elif value:
            time_values.append("true")
        else:
            time_values.append("false")
    metrics["on_time"] = time_values
    write_csv(metrics, out / "delivery_metrics.csv", delivered_at=timestamp, transit_hours=".2f")
    write_csv(report, out / "carrier_report.csv", on_time_rate=".4f",
              avg_transit_hours=".2f", revenue_usd=".2f")
    # Count rejected rows
    reason_counts = {}
    for reason in rejects["reason"]:
        if reason not in reason_counts:
            reason_counts[reason] = 0
        reason_counts[reason] += 1
    summary = {"rows_read": len(raw), "clean": len(clean),
               "rejected": len(rejects), "rejects_by_reason": reason_counts,
               "events": stats, "customers": len(customers)}
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
