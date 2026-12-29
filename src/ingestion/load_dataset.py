"""Read the UCI Bank Marketing CSV and split it into valid and rejected rows."""
import csv
import random
from dataclasses import dataclass, field
from pathlib import Path

from src.processing.validation import REQUIRED_COLUMNS, validate_row


@dataclass
class LoadResult:
    received: int = 0
    valid: list[dict] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)
    unknown_values: dict[str, int] = field(default_factory=dict)


def load_dataset(path: Path, sample_size: int | None = None, seed: int = 42) -> LoadResult:
    """Load the CSV. record_id comes from the row's position, so it is stable across runs.

    A sample is drawn at random (fixed seed): the file is ordered by date, so its first
    rows do not represent the whole campaign.
    """
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle, delimiter=";")
        header = next(reader, None)
        if header is None:
            raise ValueError("CSV file is empty")
        missing = [c for c in REQUIRED_COLUMNS if c not in header]
        if missing:
            raise ValueError(f"Missing required columns: {', '.join(missing)}")
        rows = list(enumerate(reader, start=1))

    if sample_size is not None and sample_size < len(rows):
        rows = sorted(random.Random(seed).sample(rows, sample_size))

    result = LoadResult(received=len(rows))
    for number, values in rows:
        record_id = f"record_{number:06d}"
        if len(values) != len(header):
            reason = f"expected {len(header)} fields, got {len(values)}"
            result.rejected.append({"record_id": record_id, "reason": reason})
            continue
        record, errors = validate_row(dict(zip(header, values)))
        if errors:
            result.rejected.append({"record_id": record_id, "reason": "; ".join(errors)})
            continue
        for column, value in record.items():
            if value == "unknown":
                result.unknown_values[column] = result.unknown_values.get(column, 0) + 1
        result.valid.append({"record_id": record_id, **record})
    return result
