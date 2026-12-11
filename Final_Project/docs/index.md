# teachcourses

A Python client for the UK Department for Education's Teacher Training Courses API.

The package downloads subjects, training providers, and courses as pandas
DataFrames. It supports course filters, pagination, and retries for temporary
request failures.

## Quick example

```python
import teachcourses

subjects = teachcourses.get_subjects()
courses = teachcourses.get_courses(
    year=2027,
    subject_code="G1",
    per_page=5,
    max_pages=1,
)
```

This example requests one page of Mathematics courses. Downloading data requires
an internet connection. The public API currently supports requests without an
API key.

## Documentation

```{toctree}
:maxdepth: 2

Example notebook <example>
API reference <autoapi/teachcourses/index>
```