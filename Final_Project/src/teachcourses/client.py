import requests
import pandas as pd
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

BASE_URL = "https://api.publish-teacher-training-courses.service.gov.uk/api/public/v1"

def _retry_delay(response, attempt):
    """Choose a retry delay using backoff and Retry-After."""
    delay = 2 ** attempt
    retry_after = response.headers.get("Retry-After")

    if retry_after is None:
        return delay

    try:
        seconds = int(retry_after)
    except (TypeError, ValueError):
        try:
            retry_at = parsedate_to_datetime(retry_after)
            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(tzinfo=timezone.utc)
            seconds = (retry_at - datetime.now(timezone.utc)).total_seconds()
        except (TypeError, ValueError, OverflowError):
            return delay

    return max(delay, seconds)


def _request_json(endpoint, params=None, max_attempts=3):
    """Request JSON with bounded retries for temporary failures."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1.")

    for attempt in range(max_attempts):
        try:
            response = requests.get(
                f"{BASE_URL}/{endpoint}",
                params=params,
                timeout=30,
            )
            response.raise_for_status()
            return response.json()
        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
        ):
            if attempt == max_attempts - 1:
                raise
            time.sleep(2 ** attempt)
        except requests.exceptions.HTTPError as error:
            if error.response is None:
                raise
            if error.response.status_code not in (429, 500, 502, 503, 504):
                raise
            if attempt == max_attempts - 1:
                raise
            time.sleep(_retry_delay(error.response, attempt))

def subjects_to_frame(data):
    """
    Convert a subjects API response into a cleaned table.

    Parameters
    ----------
    data : dict
        Decoded JSON from the subjects endpoint, with subject records
        stored under the "data" key.

    Returns
    -------
    pandas.DataFrame
        Six columns of subject attributes. Bursary and scholarship
        amounts are numeric, and missing values remain missing.
        An empty response returns zero rows with the same six columns.

    Raises
    ------
    KeyError
        If a required "data" or "attributes" key is missing.
    ValueError
        If a bursary or scholarship amount cannot be converted to a number.

    Notes
    -----
    This function makes no API requests. Subject codes are preserved,
    including any leading zeros.

    Examples
    --------
    >>> import teachcourses
    >>> empty = teachcourses.subjects_to_frame({"data": []})
    >>> empty.shape
    (0, 6)
    """
    columns = [
        "name",
        "code",
        "bursary_amount",
        "early_career_payments",
        "scholarship",
        "subject_knowledge_enhancement_course_available",
    ]
    subject_rows = []

    for subject in data["data"]:
        subject_rows.append(subject["attributes"])

    subjects = pd.DataFrame(subject_rows, columns=columns)

    for column in ["bursary_amount", "scholarship"]:
        subjects[column] = pd.to_numeric(subjects[column])

    return subjects


def get_subjects():
    """
    Download and clean the subject catalogue.

    Returns
    -------
    pandas.DataFrame
        Subject attributes with numeric bursary and scholarship amounts.
        Missing values remain missing.

    Raises
    ------
    requests.exceptions.RequestException
        If the API request fails after any applicable retries.

    See Also
    --------
    subjects_to_frame : Convert a downloaded subjects response into a table.

    Examples
    --------
    >>> import teachcourses
    >>> subjects = teachcourses.get_subjects()
    """
    data = _request_json("subjects")
    return subjects_to_frame(data)


def _get_paginated(endpoint, params=None, per_page=100, max_pages=None):
    """Collect records from a paginated API endpoint."""
    if type(per_page) is not int or not 1 <= per_page <= 500:
        raise ValueError("per_page must be an integer between 1 and 500.")

    if max_pages is not None:
        if type(max_pages) is not int or max_pages < 1:
            raise ValueError("max_pages must be None or a positive integer.")
            
    if params is None:
        params = {}
    else:
        params = params.copy()

    all_records = []
    page = 1

    while True:
        params["page[page]"] = page
        params["page[per_page]"] = per_page

        data = _request_json(endpoint, params=params)
        records = data["data"]

        if not records:
            break

        all_records.extend(records)

        if len(all_records) >= data["meta"]["count"]:
            break

        if max_pages is not None and page >= max_pages:
            break

        page += 1

    return all_records

def get_providers(year, per_page=100, max_pages=None):
    """
    Download providers for a recruitment cycle.

    Parameters
    ----------
    year : int or str
        Recruitment cycle year, such as 2027, or "current".
    per_page : int, default 100
        Number of records requested per page, between 1 and 500.
    max_pages : int or None, default None
        Maximum number of pages to download. Must be positive when
        supplied. None downloads all pages.

    Returns
    -------
    pandas.DataFrame
        One row per provider record, containing the API attributes.
        Empty results have no rows or columns.

    Raises
    ------
    ValueError
        If per_page or max_pages is invalid.
    requests.exceptions.RequestException
        If an API request fails after any applicable retries.

    Notes
    -----
    The API may treat an invalid year as the current recruitment cycle.

    Examples
    --------
    >>> import teachcourses
    >>> providers = teachcourses.get_providers(2027, per_page=5, max_pages=1)
    """
    records = _get_paginated(
        endpoint=f"recruitment_cycles/{year}/providers",
        per_page=per_page,
        max_pages=max_pages,
    )

    provider_rows = []

    for provider in records:
        provider_rows.append(provider["attributes"])

    return pd.DataFrame(provider_rows)


def get_courses(
    year,
    subject_code=None,
    study_type=None,
    funding_type=None,
    per_page=100,
    max_pages=None,
):
    """
    Download published courses with optional filters.

    Parameters
    ----------
    year : int or str
        Recruitment cycle year, such as 2027, or "current".
    subject_code : str or None, default None
        Subject code such as "G1", or comma-separated subject codes.
        None applies no subject filter.
    study_type : str or None, default None
        "full_time", "part_time", or "full_time_or_part_time".
        None applies no study-type filter.
    funding_type : str or None, default None
        "fee", "salary", or "apprenticeship".
        None applies no funding filter.
    per_page : int, default 100
        Number of records requested per page, between 1 and 500.
    max_pages : int or None, default None
        Maximum number of pages to download. Must be positive when
        supplied. None downloads all matching pages.

    Returns
    -------
    pandas.DataFrame
        One row per course record, containing the API attributes
        and course_id. Fields such as subject_codes retain list values.
        Empty results have no rows or columns.

    Raises
    ------
    ValueError
        If per_page or max_pages is invalid.
    requests.exceptions.RequestException
        If an API request fails after any applicable retries.

    Notes
    -----
    Only courses marked findable by the API are requested.
    This does not guarantee that applications are currently open.
    The API may treat an invalid year as the current recruitment cycle.
    The study_type filter corresponds to the returned study_mode column.

    Examples
    --------
    >>> import teachcourses
    >>> courses = teachcourses.get_courses(
    ...     2027, subject_code="G1", per_page=5, max_pages=1
    ... )
    """
    params = {"filter[findable]": "true"}

    if subject_code is not None:
        params["filter[subjects]"] = subject_code

    if study_type is not None:
        params["filter[study_type]"] = study_type

    if funding_type is not None:
        params["filter[funding_type]"] = funding_type

    records = _get_paginated(
        endpoint=f"recruitment_cycles/{year}/courses",
        params=params,
        per_page=per_page,
        max_pages=max_pages,
    )

    course_rows = []

    for course in records:
        row = course["attributes"].copy()
        row["course_id"] = course["id"]
        course_rows.append(row)

    return pd.DataFrame(course_rows)

def get_course(year, provider_code, course_code):
    """
    Download one teacher training course.

    Parameters
    ----------
    year : int or str
        Recruitment cycle year, such as 2027, or "current".
    provider_code : str
        Provider code, such as "T92".
    course_code : str
        Course code within that provider, such as "X130".

    Returns
    -------
    pandas.DataFrame
        One row containing the course attributes, plus course_id
        and provider_code.

    Raises
    ------
    requests.exceptions.HTTPError
        If the API returns an HTTP error, such as 404 for an
        unknown course, after any applicable retries.
    requests.exceptions.ConnectionError
        If connection failures persist after retries.
    requests.exceptions.Timeout
        If request timeouts persist after retries.

    Notes
    -----
    The API may fall back to the current recruitment cycle
    when an invalid year is supplied.

    Examples
    --------
    >>> import teachcourses
    >>> course = teachcourses.get_course(2027, "T92", "X130")
    """
    endpoint = (
        f"recruitment_cycles/{year}/providers/{provider_code}"
        f"/courses/{course_code}"
    )
    data = _request_json(endpoint)
    course = data["data"]

    row = course["attributes"].copy()
    row["course_id"] = course["id"]
    row["provider_code"] = provider_code

    return pd.DataFrame([row])