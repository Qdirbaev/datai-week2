"""T7: partner API client"""
from __future__ import annotations

import datetime as dt
import time
import requests


class ApiError(Exception):
    def __init__(self, status, message=""):
        super().__init__(f"API error {status}: {message}")
        self.status = status


class ApiClient:
    def __init__(self, base_url, api_key, timeout=2.0, max_retries=4, backoff=0.5, sleep=time.sleep):
        self.base_url = base_url
        if self.base_url.endswith("/"):
            self.base_url = self.base_url[:-1]
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff = backoff
        self.sleep = sleep
        self.rates_cache = {}

    def get_json(self, path, params=None):
        # Try the request again after temporary errors
        for attempt in range(self.max_retries + 1):
            wait_time = self.backoff * (2 ** attempt)
            status = None
            try:
                response = requests.get(
                    self.base_url + path,
                    params=params,
                    headers={"X-API-Key": self.api_key},
                    timeout=self.timeout
                )
                status = response.status_code
                if status == 200:
                    return response.json()
                if status not in (429, 500, 502, 503, 504):
                    raise ApiError(status)
                if "Retry-After" in response.headers:
                    wait_time = float(response.headers["Retry-After"])
            except (requests.Timeout, requests.ConnectionError):
                status = None
            if attempt == self.max_retries:
                raise ApiError(status)
            self.sleep(wait_time)

    def get_rates(self, day: dt.date) -> dict:
        # Look back when a day has no rates
        for days_back in range(8):
            current_day = day - dt.timedelta(days=days_back)
            if current_day in self.rates_cache:
                rates = self.rates_cache[current_day]
                if rates is not None:
                    return rates
                continue
            try:
                data = self.get_json("/rates", {"date": current_day.isoformat()})
                rates = data["rates"]
                self.rates_cache[current_day] = rates
                return rates
            except ApiError as error:
                if error.status != 404:
                    raise
                self.rates_cache[current_day] = None
        raise ApiError(404)

    def get_rate(self, day: dt.date, currency: str) -> float:
        if currency == "USD":
            return 1.0
        rates = self.get_rates(day)
        return float(rates[currency])

    def get_all_customers(self) -> list:
        customers = []
        page = 1
        while page is not None:
            data = self.get_json("/customers", {"page": page})
            for customer in data["items"]:
                customers.append(customer)
            page = data["next_page"]
        return customers
