"""The only fields that scoring may use.

Excluded on purpose:
  y                     the target
  duration              known only after the call
  campaign              counts the contacts of the current campaign, including the last one
  day, month, contact   describe the current campaign's contact, not the customer's history
  age, job, marital,    personal characteristics, left out to avoid sensitive targeting
  education
"""

NUMERIC_FEATURES = ["balance", "pdays", "previous"]
CATEGORICAL_FEATURES = ["default", "housing", "loan", "poutcome"]
MODEL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def select_features(record: dict) -> dict:
    return {name: record[name] for name in MODEL_FEATURES}
