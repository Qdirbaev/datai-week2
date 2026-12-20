from datetime import datetime, timedelta

import pandas as pd
from shipfast.events import delivery_metrics
from shipfast.report import carrier_report


def test_event_priority_and_empty_carrier():
    start = datetime(2026, 11, 1, 22)
    clean = pd.DataFrame([
        dict(shipment_id=sid, created_at=start, promised_date=due, status=status,
             carrier_code="A", cost=10, currency="UZS")
        for sid, status, due in [("1", "in_transit", start.date()), ("2", "cancelled", None),
                                 ("3", "delivered", None), ("4", "delivered", None)]])
    events = pd.DataFrame([dict(shipment_id=sid, type="delivered", ts=start+timedelta(hours=h))
                           for sid, h in [("1", -1), ("1", 3), ("1", 1), ("2", 1), ("3", 4)]])
    metrics = delivery_metrics(clean, events)
    assert metrics.on_time.tolist() == [True, None, None, None]
    assert metrics.transit_hours.tolist() == [1, None, 4, None]
    carriers = [{"code": c, "name": c} for c in "BA"]
    report = carrier_report(clean, metrics, carriers, lambda day, currency: 2)
    assert report.values.tolist() == [["A", "A", 3, 2, 1, 2.5, 15],
                                      ["B", "B", 0, 0, None, None, 0]]
