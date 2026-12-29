import pytest

from src.ingestion.load_dataset import load_dataset


def test_bad_rows_are_rejected_with_reasons(sample_csv):
    result = load_dataset(sample_csv)
    assert (result.received, len(result.valid), len(result.rejected)) == (4, 2, 2)
    assert "age" in result.rejected[0]["reason"]
    assert "fields" in result.rejected[1]["reason"]


def test_record_ids_follow_file_position(sample_csv):
    assert [r["record_id"] for r in load_dataset(sample_csv).valid] == [
        "record_000001", "record_000004"]


def test_sample_is_reproducible(sample_csv):
    assert load_dataset(sample_csv, 2).valid == load_dataset(sample_csv, 2).valid


def test_comma_separated_file_is_refused(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("age,job,y\n1,a,no", encoding="utf-8")
    with pytest.raises(ValueError, match="Missing required columns"):
        load_dataset(path)
