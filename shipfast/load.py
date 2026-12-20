"""T9: idempotent load into PostgreSQL."""
from __future__ import annotations

import psycopg
import pandas as pd

DDL = """
CREATE SCHEMA IF NOT EXISTS shipfast;
CREATE TABLE IF NOT EXISTS shipfast.shipments (
    shipment_id    text PRIMARY KEY,
    customer_phone text,
    carrier_code   text NOT NULL,
    origin_city    text NOT NULL,
    dest_city      text NOT NULL,
    created_at     timestamp NOT NULL,
    promised_date  date,
    weight_kg      numeric(10,3) NOT NULL,
    cost           numeric(14,2) NOT NULL,
    currency       char(3) NOT NULL,
    status         text NOT NULL,
    updated_at     timestamp NOT NULL
);
"""


def load_shipments(clean, dsn: str) -> None:
    """T9. Create the table if needed and upsert `clean` (re-running must not duplicate; older data never wins)."""
    columns = ["shipment_id", "customer_phone", "carrier_code", "origin_city",
               "dest_city", "created_at", "promised_date", "weight_kg",
               "cost", "currency", "status", "updated_at"]
    sql = """
    INSERT INTO shipfast.shipments
    (shipment_id, customer_phone, carrier_code, origin_city, dest_city,
     created_at, promised_date, weight_kg, cost, currency, status, updated_at)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    ON CONFLICT (shipment_id) DO UPDATE SET
        customer_phone = EXCLUDED.customer_phone,
        carrier_code = EXCLUDED.carrier_code,
        origin_city = EXCLUDED.origin_city,
        dest_city = EXCLUDED.dest_city,
        created_at = EXCLUDED.created_at,
        promised_date = EXCLUDED.promised_date,
        weight_kg = EXCLUDED.weight_kg,
        cost = EXCLUDED.cost,
        currency = EXCLUDED.currency,
        status = EXCLUDED.status,
        updated_at = EXCLUDED.updated_at
    WHERE shipfast.shipments.updated_at < EXCLUDED.updated_at
    """
    # Make the table
    with psycopg.connect(dsn) as connection:
        with connection.cursor() as cursor:
            cursor.execute(DDL)
            # Save each shipment
            for index, row in clean.iterrows():
                values = []
                for column in columns:
                    value = row[column]
                    if pd.isna(value):
                        value = None
                    values.append(value)
                cursor.execute(sql, values)
