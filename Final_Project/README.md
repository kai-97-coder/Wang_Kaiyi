# teachcourses

A Python client for the UK Department for Education's Teacher Training
Courses API.

teachcourses downloads subjects, training providers, and courses as pandas
DataFrames. It handles pagination, supports course filters, and retries
temporary request failures.

## Installation from TestPyPI

Requires Python 3.13 or later. Run these commands in your Python environment:

```bash
python -m pip install "pandas>=3.1.2" "requests>=2.34.2"
python -m pip install --index-url https://test.pypi.org/simple/ --no-deps teachcourses==0.1.0
```

See the [teachcourses documentation](https://teachcourses.readthedocs.io/en/latest/)
for the worked example notebook and API reference.

## Installation from source

Requires Python 3.13 or later.

With uv installed, run the following from the Final_Project directory
containing pyproject.toml:

```bash
uv sync
```

Use `uv run python` to start Python in the project's environment.

## Quick example

```python
import teachcourses

subjects = teachcourses.get_subjects()

courses = teachcourses.get_courses(
    year=2027,
    subject_code="G1",
    study_type="full_time",
    funding_type="fee",
    per_page=5,
    max_pages=2,
)

print(courses[["name", "code", "study_mode", "funding_type"]])
```

This example requests up to ten published Mathematics courses matching
the study and funding filters.

## Public functions

- `get_subjects()`: download and clean the subject catalogue.
- `get_providers(year, ...)`: download training providers.
- `get_courses(year, ...)`: download published courses with optional filters.
- `get_course(year, provider_code, course_code)`: retrieve one course.
- `subjects_to_frame(data)`: clean an existing subjects response without
  making an API request.

## API access and data limitations

The public endpoints used by this package currently require no API key.
Downloading data requires an internet connection.

- Pagination is automatic. Setting max_pages limits the downloaded subset.
- Missing values remain missing rather than being replaced with zero.
- Published courses are not necessarily open for applications.
- Invalid recruitment years may fall back to the API's current cycle.
- Live results may change as providers update their information.

Requests use up to three total attempts for temporary connection failures,
timeouts, HTTP 429, and selected server errors. Valid Retry-After headers
are respected. Unresolved failures raise requests exceptions.

## Tests

Run the automated tests from the project directory:

```bash
uv run pytest
```

The tests use simulated responses and do not require live API requests.

## Documentation

The worked example is in `docs/example.ipynb`.

Build the documentation website with:

```bash
uv run --group docs sphinx-build -b html docs docs/_build/html
```

Open `docs/_build/html/index.html` in a browser to view the example
notebook and API reference.
