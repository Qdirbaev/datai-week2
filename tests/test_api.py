from datetime import date
from unittest.mock import Mock, patch

import pytest
import requests
from shipfast.api import ApiClient, ApiError


def response(status, data=None, **headers):
    result = Mock(status_code=status, headers=headers)
    result.json.return_value = data
    return result


@patch("requests.get")
def test_retry_and_cache(get):
    waits = []
    client = ApiClient("http://local/", "key", sleep=waits.append)
    get.side_effect = [requests.Timeout(), response(429, **{"Retry-After": "3"}),
                       response(404), response(200, {"rates": {"UZS": 12000}})]
    day = date(2026, 11, 1)
    assert client.get_rate(day, "USD") == 1
    assert client.get_rate(day, "UZS") == client.get_rate(day, "UZS") == 12000
    assert waits == [0.5, 3]
    assert get.call_count == 4
    assert get.call_args.kwargs["params"] == {"date": "2026-10-31"}


@patch("requests.get")
def test_limits(get):
    client = ApiClient("http://local", "key", sleep=lambda _: None)
    get.return_value = response(404)
    with pytest.raises(ApiError):
        client.get_rates(date.today())
    assert get.call_count == 8
    get.side_effect = [response(503)] * 4 + [requests.ConnectionError()]
    with pytest.raises(ApiError) as error:
        client.get_json("/")
    assert error.value.status is None
    assert get.call_count == 13
