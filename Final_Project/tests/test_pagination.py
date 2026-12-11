import pytest
import teachcourses.client as client


class FakeResponse:
    """Represent a successful API response for testing."""

    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        pass

    def json(self):
        return self.payload


def test_pagination_collects_two_pages(monkeypatch):
    pages = {
        1: {"data": [{"id": "A"}], "meta": {"count": 2}},
        2: {"data": [{"id": "B"}], "meta": {"count": 2}},
    }
    requested_pages = []

    def fake_get(url, params, timeout):
        page = params["page[page]"]
        requested_pages.append(page)
        return FakeResponse(pages[page])

    monkeypatch.setattr(client.requests, "get", fake_get)

    records = client._get_paginated(
        endpoint="recruitment_cycles/2027/providers",
        per_page=1,
    )

    assert records == [{"id": "A"}, {"id": "B"}]
    assert requested_pages == [1, 2]

def test_pagination_rejects_invalid_settings(monkeypatch):
    def fake_request(endpoint, params=None):
        raise AssertionError(
            "Invalid settings must be rejected before making a request."
        )

    monkeypatch.setattr(client, "_request_json", fake_request)

    invalid_settings = [
        (0, None),
        (501, None),
        (1.5, None),
        (True, None),
        (100, 0),
        (100, -1),
        (100, 1.5),
        (100, True),
    ]

    for per_page, max_pages in invalid_settings:
        with pytest.raises(ValueError):
            client._get_paginated(
                endpoint="subjects",
                per_page=per_page,
                max_pages=max_pages,
            )