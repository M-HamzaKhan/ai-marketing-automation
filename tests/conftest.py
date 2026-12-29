import pytest

HEADER = ["age", "job", "marital", "education", "default", "balance", "housing", "loan",
          "contact", "day", "month", "duration", "campaign", "pdays", "previous",
          "poutcome", "y"]
GOOD = ["40", "management", "married", "tertiary", "no", "2000", "no", "no",
        "cellular", "5", "may", "100", "1", "90", "2", "success", "yes"]


@pytest.fixture
def sample_csv(tmp_path):
    bad_age = ["abc", *GOOD[1:]]
    short = GOOD[:5]
    path = tmp_path / "sample.csv"
    path.write_text("\n".join(";".join(r) for r in [HEADER, GOOD, bad_age, short, GOOD]),
                    encoding="utf-8")
    return path
