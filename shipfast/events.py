"""T5–T6: tracking events and delivery metrics."""
from __future__ import annotations

import pandas as pd


def read_events(folder) -> tuple[pd.DataFrame, dict]:
    """T5. Read every *.jsonl file in folder -> (events DataFrame, stats dict)."""
    raise NotImplementedError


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
