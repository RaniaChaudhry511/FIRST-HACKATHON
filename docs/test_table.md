# Test results

The project virtual environment (Python 3.12.10) ran the suite. The system `python` resolved to Python 3.14.4, where Windows Application Control blocked SQLAlchemy's compiled extension during collection.

| Test ID | Type | Input | Expected result | Observed result | Status |
|---|---|---|---|---|---|
| T1 | Normal | Allowed method/channel, amount 3500 PKR, valid datetime | Probability and boolean flag returned; prediction saved | Probability was in range, flag was boolean, and the prediction row was saved (`PASSED`) | PASS |
| T2 | Invalid | Amount -1 PKR with allowed method/channel and valid datetime | Clear amount error; no prediction saved | `ValueError` containing "amount" was raised; zero predictions were saved (`PASSED`) | PASS |
| T3 | Edge | Amount equals 2500 PKR service minimum; time is midnight (hour 0) | Prediction accepted and saved | Minimum matched the quote; midnight input produced a saved prediction (`PASSED`) | PASS |
| T4 | Login | Correct username with wrong password | Login returns `None` | Login returned `None` (`PASSED`) | PASS |
| T5 | Security | Register an already registered username | Duplicate registration rejected | Registration raised `ValueError` (`PASSED`) | PASS |
| T6 | Security | Two users each have a prediction; query the second user's history | Second user's history excludes the first user's prediction | Only the second user's prediction was returned (`PASSED`) | PASS |
