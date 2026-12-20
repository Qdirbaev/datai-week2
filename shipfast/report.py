"""T8: carrier report."""
from __future__ import annotations

import pandas as pd

REPORT_COLUMNS = ["carrier_code", "carrier_name", "shipments", "delivered", "on_time_rate",
                  "avg_transit_hours", "revenue_usd"]


def carrier_report(clean: pd.DataFrame, metrics: pd.DataFrame, carriers: list[dict], get_rate) -> pd.DataFrame:
    """T8. One row per carrier in carriers.json, sorted by carrier_code. get_rate(date, currency) -> float."""
    from math import fsum

    by_id = {m.shipment_id: m for m in metrics.itertuples(index=False)}
    groups = {}
    for row in clean.itertuples(index=False):
        if row.status != "cancelled":
            groups.setdefault(row.carrier_code, []).append(row)

    results = []
    for carrier in sorted(carriers, key=lambda c: c["code"]):
        code = carrier["code"]
        shipments = groups.get(code, [])
        deliveries = [by_id[s.shipment_id] for s in shipments
                      if pd.notna(by_id[s.shipment_id].delivered_at)]
        flags = [m.on_time for m in deliveries if pd.notna(m.on_time)]
        rate = round(sum(flags) / len(flags), 4) if flags else None
        hours = (round(fsum(m.transit_hours for m in deliveries) / len(deliveries), 2)
                 if deliveries else None)
        revenue = fsum(float(s.cost) / get_rate(s.created_at.date(), s.currency)
                       for s in shipments)
        results.append((code, carrier["name"], len(shipments), len(deliveries),
                        rate, hours, round(revenue, 2)))
    return pd.DataFrame(results, columns=REPORT_COLUMNS, dtype=object)
