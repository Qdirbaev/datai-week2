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
    """Calculate delivery time for each shipment"""
    # Save start times
    start_times = {}
    for index, shipment in clean.iterrows():
        shipment_id = shipment["shipment_id"]
        start_times[shipment_id] = shipment["created_at"]
    delivery_times = {}
    # Find first delivery
    for index, event in events.iterrows():
        shipment_id = event["shipment_id"]
        if shipment_id not in start_times:
            continue
        if event["type"] != "delivered":
            continue
        event_time = event["ts"]
        if event_time < start_times[shipment_id]:
            continue
        if shipment_id not in delivery_times:
            delivery_times[shipment_id] = event_time
        elif event_time < delivery_times[shipment_id]:
            delivery_times[shipment_id] = event_time
    # Build results
    rows = []
    for index, shipment in clean.iterrows():
        shipment_id = shipment["shipment_id"]
        delivered_at = None
        transit_hours = None
        on_time = None
        if shipment["status"] != "cancelled":
            if shipment_id in delivery_times:
                delivered_at = delivery_times[shipment_id]
                start_time = shipment["created_at"]
                hours = (delivered_at - start_time).total_seconds() / 3600
                transit_hours = round(hours, 2)
                promised_date = shipment["promised_date"]
                if pd.notna(promised_date):
                    on_time = delivered_at.date() <= promised_date
        rows.append([shipment_id, delivered_at, transit_hours, on_time])
    result = pd.DataFrame(rows, columns=["shipment_id", "delivered_at", "transit_hours", "on_time"], dtype=object)
    result = result.sort_values("shipment_id")
    return result.reset_index(drop=True)
