import json
from datetime import datetime
from decimal import Decimal
from threading import Thread

import pandas as pd

from mock_api.server import make_server
from shipfast import main, cleaning


def test_pipeline(tmp_path, monkeypatch):
    api = make_server(port=0, flaky=False)
    thread = Thread(target=api.serve_forever, daemon=True)
    thread.start()
    start = datetime(2026, 11, 3, 10)
    raw = pd.DataFrame([dict(shipment_id="A", created_at=str(start), promised_date="2026-11-03",
                             updated_at=str(start), weight_kg="1", cost="10", currency="UZS",
                             origin_city="X", dest_city="X", customer_phone="", carrier_code="AB",
                             status="in_transit")])
    monkeypatch.setattr(main, "load_reference", lambda _: ([dict(code="AB", name="AB")], {"X": []}))
    monkeypatch.setattr(main, "read_shipments", lambda _: raw)
    monkeypatch.setattr(cleaning, "parse_datetime", datetime.fromisoformat)
    monkeypatch.setattr(cleaning, "parse_date", lambda s: start.date())
    monkeypatch.setattr(cleaning, "parse_weight", float)
    monkeypatch.setattr(cleaning, "parse_amount", Decimal)
    monkeypatch.setattr(cleaning, "normalize_phone", lambda s: None)
    events = pd.DataFrame([dict(shipment_id="A", type="delivered", ts=start)])
    monkeypatch.setattr(main, "read_events", lambda _: (events, {"events": 1}))
    out = tmp_path / "out"
    try:
        assert main.main(["--data", str(tmp_path), "--out", str(out), "--api-url",
                          f"http://127.0.0.1:{api.server_port}", "--api-key", "dev-key"]) == 0
    finally:
        api.shutdown()
        api.server_close()
        thread.join()
    assert len(list(out.iterdir())) == 5
    assert json.loads((out / "summary.json").read_text())["customers"] == 2500
    assert ",1.000,10.00," in (out / "clean_shipments.csv").read_text()
    assert ",0.00,true" in (out / "delivery_metrics.csv").read_text()
    assert ",1.0000,0.00," in (out / "carrier_report.csv").read_text()
