import pandas as pd
import teachcourses


def test_subjects_to_frame():
    data = {
        "data": [
            {
                "attributes": {
                    "name": "Example A",
                    "code": "00",
                    "bursary_amount": "10000",
                    "scholarship": None,
                }
            },
            {
                "attributes": {
                    "name": "Example B",
                    "code": None,
                    "bursary_amount": None,
                    "scholarship": "20000",
                }
            },
        ]
    }

    result = teachcourses.subjects_to_frame(data)

    assert len(result) == 2
    assert result.loc[0, "code"] == "00"
    assert pd.isna(result.loc[1, "code"])
    assert result.loc[0, "bursary_amount"] == 10000
    assert result.loc[1, "scholarship"] == 20000
    assert pd.isna(result.loc[0, "scholarship"])
    assert pd.isna(result.loc[1, "bursary_amount"])

def test_get_courses_passes_filters(monkeypatch):
    def fake_get_paginated(endpoint, params, per_page, max_pages):
        assert endpoint == "recruitment_cycles/2027/courses"
        assert params == {
            "filter[findable]": "true",
            "filter[subjects]": "G1",
            "filter[study_type]": "full_time",
            "filter[funding_type]": "fee",
        }
        assert per_page == 5
        assert max_pages == 2

        return [
            {
                "id": "123",
                "attributes": {
                    "name": "Example course",
                    "code": "M001",
                },
            }
        ]

    monkeypatch.setattr(
        teachcourses.client,
        "_get_paginated",
        fake_get_paginated,
    )

    result = teachcourses.get_courses(
        year=2027,
        subject_code="G1",
        study_type="full_time",
        funding_type="fee",
        per_page=5,
        max_pages=2,
    )

    assert len(result) == 1
    assert result.loc[0, "course_id"] == "123"
    assert result.loc[0, "code"] == "M001"

def test_subjects_to_frame_handles_empty_response():
    result = teachcourses.subjects_to_frame({"data": []})

    assert result.shape == (0, 6)
    assert pd.api.types.is_numeric_dtype(result["bursary_amount"])
    assert pd.api.types.is_numeric_dtype(result["scholarship"])

def test_get_course_returns_one_course(monkeypatch):
    payload = {
        "data": {
            "id": "123",
            "attributes": {
                "name": "Example course",
                "code": "X130",
            },
        }
    }

    def fake_request(endpoint, params=None):
        assert endpoint == (
            "recruitment_cycles/2027/providers/T92/courses/X130"
        )
        return payload

    monkeypatch.setattr(
        teachcourses.client, "_request_json", fake_request
    )

    result = teachcourses.get_course(
        year=2027,
        provider_code="T92",
        course_code="X130",
    )

    assert len(result) == 1
    assert result.loc[0, "course_id"] == "123"
    assert result.loc[0, "provider_code"] == "T92"
    assert result.loc[0, "code"] == "X130"
    assert "course_id" not in payload["data"]["attributes"]
    assert "provider_code" not in payload["data"]["attributes"]