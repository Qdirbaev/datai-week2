"""Extra checks for T1-T3 and T5. Run with python -m pytest -q tests/test_practice.py."""
import json
from datetime import datetime
from decimal import Decimal

import pytest

from shipfast.parsing import parse_amount, parse_datetime, parse_date, parse_weight, normalize_phone
from shipfast.events import read_events


@pytest.mark.parametrize("raw,expected", [
    ("1.250,50", "1250.50"), ("-125,000", "-125000.00"), ("98 000 so'm", "98000.00"),
    (12, "12.00"), (Decimal("1.5"), "1.50")])
def test_amount_format(raw, expected):
    assert str(parse_amount(raw)) == expected


@pytest.mark.parametrize("raw", ["12,34,567", "1234,567", "1.000,123", "12x"])
def test_amount_errors(raw):
    with pytest.raises(ValueError):
        parse_amount(raw)


def test_time():
    assert parse_datetime("2026-11-03T23:15:00+03:00") == datetime(2026, 11, 4, 1, 15)
    assert parse_datetime("1000000000") == datetime(2001, 9, 9, 6, 46, 40)
    with pytest.raises(ValueError):
        parse_datetime("2026-11-03")
    with pytest.raises(ValueError):
        parse_date("31.11.2026")


def test_phone():
    assert normalize_phone("8 90 123-45-67") == "+998901234567"
    assert normalize_phone("+998 90 123 45 67") == "+998901234567"
    assert normalize_phone("123") is None


def test_weight():
    assert parse_weight("2,25 KG") == 2.25
    assert parse_weight("125g") == 0.125
    assert parse_weight("") is None
    with pytest.raises(ValueError):
        parse_weight("3lb")


def test_events(tmp_path):
    event = dict(event_id="E", shipment_id="A", type="delivered", ts="2026-11-01T23:00:00Z")
    (tmp_path / "b.jsonl").write_text(json.dumps(dict(event, shipment_id="B")))
    (tmp_path / "a.jsonl").write_text("\n".join(["", "{", "[]", "{}", json.dumps(event)]))
    (tmp_path / "ignored.txt").write_text("broken")
    result, stats = read_events(tmp_path)
    assert stats == dict(files=2, lines=5, bad_lines=3, duplicates=1, events=1)
    assert result.shipment_id.tolist() == ["A"]
    assert result.ts.iloc[0] == datetime(2026, 11, 2, 4)
