"""T5–T6: tracking events and delivery metrics."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from .parsing import parse_datetime


def read_events(folder) -> tuple[pd.DataFrame, dict]:
    """T5. Read every *.jsonl file in folder -> (events DataFrame, stats dict)."""
    # Count files and lines
    stats = {"files": 0, "lines": 0, "bad_lines": 0, "duplicates": 0, "events": 0}
    rows = []
    used_ids = set()
    files = list(Path(folder).glob("*.jsonl"))
    files.sort()
    for file in files:
        stats["files"] += 1
        with open(file, encoding="utf-8") as source:
            for line in source:
                if line.strip() == "":
                    continue
                stats["lines"] += 1
                try:
                    item = json.loads(line)
                except ValueError:
                    stats["bad_lines"] += 1
                    continue
                if not isinstance(item, dict):
                    stats["bad_lines"] += 1
                    continue
                # Check needed values
                bad = False
                for name in ("event_id", "shipment_id", "type", "ts"):
                    if name not in item or not item[name]:
                        bad = True
                if bad:
                    stats["bad_lines"] += 1
                    continue
                try:
                    time = parse_datetime(item["ts"])
                except (ValueError, TypeError):
                    stats["bad_lines"] += 1
                    continue
                if time is None:
                    stats["bad_lines"] += 1
                    continue
                # Skip repeated events
                if item["event_id"] in used_ids:
                    stats["duplicates"] += 1
                    continue
                used_ids.add(item["event_id"])
                rows.append([item["event_id"], item["shipment_id"], item["type"], time])
    events = pd.DataFrame(rows, columns=["event_id", "shipment_id", "type", "ts"])
    events = events.sort_values(["ts", "event_id"])
    events = events.reset_index(drop=True)
    stats["events"] = len(events)
    return events, stats


def delivery_metrics(clean: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """T6. One row per clean shipment: shipment_id, delivered_at, transit_hours, on_time."""
    starts = dict(zip(clean.shipment_id, clean.created_at))
    first = {}
    for event in events.itertuples(index=False):
        sid = event.shipment_id
        if event.type != "delivered" or sid not in starts or event.ts < starts[sid]:
            continue
        if sid not in first or event.ts < first[sid]:
            first[sid] = event.ts

    rows = []
    for row in clean.sort_values("shipment_id").itertuples(index=False):
        end = None if row.status == "cancelled" else first.get(row.shipment_id)
        hours = on_time = None
        if end is not None:
            hours = round((end - row.created_at).total_seconds() / 3600, 2)
            if pd.notna(row.promised_date):
                on_time = end.date() <= row.promised_date
        rows.append((row.shipment_id, end, hours, on_time))
    return pd.DataFrame(rows, dtype=object,
                        columns=["shipment_id", "delivered_at", "transit_hours", "on_time"])
