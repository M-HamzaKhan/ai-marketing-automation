"""Row-level validation rules."""

YES_NO = {"yes", "no"}
CATEGORIES = {
    "job": {"admin.", "blue-collar", "entrepreneur", "housemaid", "management", "retired",
            "self-employed", "services", "student", "technician", "unemployed", "unknown"},
    "marital": {"divorced", "married", "single", "unknown"},
    "education": {"primary", "secondary", "tertiary", "unknown"},
    "default": YES_NO,
    "housing": YES_NO,
    "loan": YES_NO,
    "contact": {"cellular", "telephone", "unknown"},
    "month": {"jan", "feb", "mar", "apr", "may", "jun",
              "jul", "aug", "sep", "oct", "nov", "dec"},
    "poutcome": {"failure", "other", "success", "unknown"},
    "y": YES_NO,
}
# column -> (minimum, maximum); None means unbounded
INTEGERS = {
    "age": (18, 120),
    "balance": (None, None),
    "day": (1, 31),
    "duration": (0, None),
    "campaign": (1, None),
    "pdays": (-1, None),
    "previous": (0, None),
}
REQUIRED_COLUMNS = [*CATEGORIES, *INTEGERS]


def validate_row(row: dict[str, str]) -> tuple[dict, list[str]]:
    """Return the typed record and a list of problems (empty if the row is valid)."""
    record, errors = {}, []
    for column, allowed in CATEGORIES.items():
        value = (row.get(column) or "").strip()
        if value not in allowed:
            errors.append(f"{column}: unexpected value {value!r}")
        record[column] = value
    for column, (low, high) in INTEGERS.items():
        value = (row.get(column) or "").strip()
        try:
            number = int(value)
        except ValueError:
            errors.append(f"{column}: not an integer {value!r}")
            continue
        if (low is not None and number < low) or (high is not None and number > high):
            errors.append(f"{column}: {number} out of range")
        record[column] = number
    return record, errors
