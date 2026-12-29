# Scoring evaluation

Features: balance, pdays, previous, default, housing, loan, poutcome. `duration` and `y` are never inputs.
Precision, recall and F1 are for the top 20% of each ranking.

## Random split (stratified 75/25)

Positive rate: train 11.7%, test 11.7%

| Method | Precision | Recall | F1 | ROC-AUC | Average precision |
|---|---|---|---|---|---|
| Rules | 0.272 | 0.464 | 0.343 | 0.703 | 0.311 |
| Logistic regression | 0.276 | 0.472 | 0.348 | 0.712 | 0.344 |

## Time split (train on first 75%, test on last 25%)

Positive rate: train 6.3%, test 27.8%

| Method | Precision | Recall | F1 | ROC-AUC | Average precision |
|---|---|---|---|---|---|
| Rules | 0.569 | 0.409 | 0.476 | 0.733 | 0.508 |
| Logistic regression | 0.573 | 0.411 | 0.479 | 0.744 | 0.534 |

## Limitations

- The rule weights were set by hand after exploring the whole dataset, so the rule results on test data are somewhat optimistic.
- The positive rate rises sharply over the file, which is ordered by date.
- Historical data from one bank: a learning demonstration, not a decision system.
