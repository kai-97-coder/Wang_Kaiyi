import pytest
import teachcourses.client as client


class FakeResponse:
    def __init__(self, status_code, headers=None):
        self.status_code = status_code
        self.headers = {} if headers is None else headers

    def raise_for_status(self):
        if self.status_code >= 400:
            raise client.requests.exceptions.HTTPError(
                "Simulated HTTP error", response=self
            )

    def json(self):
        return {"data": []}


def test_request_recovers_from_rate_limit(monkeypatch):
    requested = []
    waits = []
    responses = [
        FakeResponse(429, {"Retry-After": "5"}),
        FakeResponse(200),
    ]

    def fake_get(url, params, timeout):
        requested.append(url)
        return responses[len(requested) - 1]

    monkeypatch.setattr(client.requests, "get", fake_get)
    monkeypatch.setattr(client.time, "sleep", waits.append)

    result = client._request_json("subjects")

    assert result == {"data": []}
    assert len(requested) == 2
    assert waits == [5]


def test_request_does_not_retry_404(monkeypatch):
    requested = []
    waits = []

    def fake_get(url, params, timeout):
        requested.append(url)
        return FakeResponse(404)

    monkeypatch.setattr(client.requests, "get", fake_get)
    monkeypatch.setattr(client.time, "sleep", waits.append)

    with pytest.raises(client.requests.exceptions.HTTPError):
        client._request_json("subjects")

    assert len(requested) == 1
    assert waits == []


def test_request_stops_after_three_attempts(monkeypatch):
    requested = []
    waits = []

    def fake_get(url, params, timeout):
        requested.append(url)
        return FakeResponse(429)

    monkeypatch.setattr(client.requests, "get", fake_get)
    monkeypatch.setattr(client.time, "sleep", waits.append)

    with pytest.raises(client.requests.exceptions.HTTPError):
        client._request_json("subjects", max_attempts=3)

    assert len(requested) == 3
    assert waits == [1, 2]