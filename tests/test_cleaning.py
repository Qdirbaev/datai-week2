from datetime import datetime
from decimal import Decimal

import pandas as pd
import shipfast.cleaning as cleaning


def test_latest_before_validation(monkeypatch):
    monkeypatch.setattr(cleaning, "parse_datetime", datetime.fromisoformat)
    monkeypatch.setattr(cleaning, "parse_date", lambda s: None)
    monkeypatch.setattr(cleaning, "parse_weight", float)
    monkeypatch.setattr(cleaning, "parse_amount", Decimal)
    monkeypatch.setattr(cleaning, "normalize_phone", lambda s: None)
    row = dict(shipment_id=" A ", created_at="2026-01-01 12:00:00", promised_date="",
               updated_at="2026-01-02 12:00:00", weight_kg="1", cost="10", currency=" usd ",
               origin_city=" x ", dest_city="City", customer_phone="", carrier_code=" ab ",
               status="Canceled")
    raw = pd.DataFrame([row, dict(row, shipment_id=" "), dict(row, weight_kg="0", cost="-1"),
                        dict(row, shipment_id="B")])
    clean, bad = cleaning.clean_shipments(raw, [{"code": "AB"}], {"City": ["X"]})
    assert bad.values.tolist() == [[2, "", "MISSING_ID"], [3, "A", "BAD_WEIGHT"]]
    assert clean[["shipment_id", "status", "origin_city"]].values.tolist() == [
        ["B", "cancelled", "City"]]
