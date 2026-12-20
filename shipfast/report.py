"""T8: carrier report."""
from __future__ import annotations

import pandas as pd

REPORT_COLUMNS = ["carrier_code", "carrier_name", "shipments", "delivered", "on_time_rate",
                  "avg_transit_hours", "revenue_usd"]


def carrier_report(clean: pd.DataFrame, metrics: pd.DataFrame, carriers: list[dict], get_rate) -> pd.DataFrame:
    """Build one report row for each carrier"""
    # Find metrics by ID
    metrics_by_id = {}
    for index, metric in metrics.iterrows():
        shipment_id = metric["shipment_id"]
        metrics_by_id[shipment_id] = metric
    rows = []
    for carrier in carriers:
        carrier_code = carrier["code"]
        shipment_count = 0
        delivered_count = 0
        on_time_count = 0
        known_time_count = 0
        total_hours = 0
        total_revenue = 0
        # Read this carrier's shipments
        for index, shipment in clean.iterrows():
            if shipment["carrier_code"] != carrier_code:
                continue
            if shipment["status"] == "cancelled":
                continue
            shipment_count += 1
            shipment_id = shipment["shipment_id"]
            metric = metrics_by_id[shipment_id]
            if pd.notna(metric["delivered_at"]):
                delivered_count += 1
                total_hours += metric["transit_hours"]
            if pd.notna(metric["on_time"]):
                known_time_count += 1
                if metric["on_time"]:
                    on_time_count += 1
            day = shipment["created_at"].date()
            currency = shipment["currency"]
            rate = get_rate(day, currency)
            total_revenue += float(shipment["cost"]) / rate
        on_time_rate = None
        average_hours = None
        if known_time_count > 0:
            on_time_rate = round(on_time_count / known_time_count, 4)
        if delivered_count > 0:
            average_hours = round(total_hours / delivered_count, 2)
        rows.append([carrier_code, carrier["name"], shipment_count, delivered_count,
                     on_time_rate, average_hours, round(total_revenue, 2)])
    report = pd.DataFrame(rows, columns=REPORT_COLUMNS, dtype=object)
    report = report.sort_values("carrier_code")
    return report.reset_index(drop=True)
