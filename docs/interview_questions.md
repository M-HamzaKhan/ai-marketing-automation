# Interview practice

**What does the project do?**
It takes a public marketing dataset, ranks records, writes campaign drafts with AI, waits for
a person to approve them and produces a report. n8n runs the steps and Python does the logic.

**Why n8n and Python together?**
n8n is good at connecting steps and showing the flow. Python is better for rules I want to test.

**Why did you not use call duration?**
It is only known after the call, and it is strongly linked to the result. Using it would be
target leakage: good test numbers that could never happen in real use.

**Why rules and not a machine learning model?**
I compared them. ROC-AUC was 0.703 for rules and 0.712 for logistic regression. The rules are
almost as good and much easier to explain.

**Is that score good?**
It is modest. In the top 20% about 27% said yes, against 12% overall. It ranks better than
chance, but it cannot say what one person will do.

**Why is accuracy not reported?**
Only about 12% said yes. Saying "no" for everyone would be about 88% accurate and useless.

**How do you stop the AI from inventing offers?**
The prompt forbids it, the reply must match a fixed JSON format, pattern checks refuse numbers
and guarantees, and a person reviews every draft. No single step is enough alone.

**What happens when the AI service is down?**
The call is tried up to 3 times, then logged as failed. Running again only creates the missing
drafts. This happened during testing with a "high demand" error.

**What protects personal data?**
The dataset has no names or contact details. Only segment totals are sent to the model.

**What would you change for real use?**
Current data with consent, a model checked for fairness and drift, user accounts, a real
database, email with unsubscribe handling, and a legal review.
