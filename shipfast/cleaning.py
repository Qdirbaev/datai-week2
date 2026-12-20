"""T4: shipment cleaning."""
from __future__ import annotations

from datetime import datetime
import json
import pathlib

import pandas as pd

from .parsing import normalize_phone, parse_amount, parse_date, parse_datetime, parse_weight  # noqa: F401

CLEAN_COLUMNS = ["shipment_id", "customer_phone", "carrier_code", "origin_city", "dest_city", "created_at",
                 "promised_date", "weight_kg", "cost", "currency", "status", "updated_at"]


def load_reference(data_dir) -> tuple[list[dict], dict]:
    """Given: returns (carriers, cities) from carriers.json and cities.json."""
    d = pathlib.Path(data_dir)
    carriers = json.loads((d / "carriers.json").read_text(encoding="utf-8"))["carriers"]
    cities = json.loads((d / "cities.json").read_text(encoding="utf-8"))
    return carriers, cities


def read_shipments(path) -> pd.DataFrame:
    """Given: every column as a string, empty cells as "" (not NaN)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")


def clean_shipments(raw: pd.DataFrame, carriers: list[dict], cities: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """T4. Returns (clean, rejects). See TASKS.md for the exact rules, columns and order."""
    # Save carrier codes
    codes = set()
    for carrier in carriers:
        codes.add(carrier["code"].strip().upper())
    # Save city names
    names = {}
    for city in cities:
        names[city.strip().casefold()] = city
        for alias in cities[city]:
            names[alias.strip().casefold()] = city
    # Keep newest rows
    latest = {}
    rejects = []
    for n, row in enumerate(raw.itertuples(index=False), 1):
        sid = row.shipment_id.strip()
        if not sid:
            rejects.append((n, "", "MISSING_ID"))
        # Keep later row
        elif sid not in latest or row.updated_at >= latest[sid][1].updated_at:
            latest[sid] = (n, row)

    # Check saved rows
    records = []
    for sid in sorted(latest):
        n, row = latest[sid]
        # Check date, weight, cost
        try:
            reason = "BAD_DATE"
            created = parse_datetime(row.created_at)
            promised = parse_date(row.promised_date)
            if created is None:
                raise ValueError
            reason = "BAD_WEIGHT"
            weight = parse_weight(row.weight_kg)
            if weight is None or weight <= 0:
                raise ValueError
            reason = "BAD_COST"
            cost = parse_amount(row.cost)
            if cost is None or cost <= 0:
                raise ValueError
        except ValueError:
            rejects.append((n, sid, reason))
            continue

        # Check names and status
        code = row.carrier_code.strip().upper()
        origin = names.get(row.origin_city.strip().casefold())
        dest = names.get(row.dest_city.strip().casefold())
        status = row.status.strip().lower().replace("-", "_").replace(" ", "_")
        if status == "canceled":
            status = "cancelled"
        if code not in codes:
            rejects.append((n, sid, "UNKNOWN_CARRIER"))
        elif not origin or not dest:
            rejects.append((n, sid, "UNKNOWN_CITY"))
        elif status not in {"created", "in_transit", "delivered", "cancelled", "lost"}:
            rejects.append((n, sid, "BAD_STATUS"))
        else:
            records.append((sid, normalize_phone(row.customer_phone), code, origin, dest,
                            created, promised, weight, cost, row.currency.strip().upper(),
                            status, datetime.fromisoformat(row.updated_at)))

    return (pd.DataFrame(records, columns=CLEAN_COLUMNS),
            pd.DataFrame(sorted(rejects), columns=["row", "shipment_id", "reason"]))
