Sahulat App: Payment Fraud Check

Sahulat is a proposed Pakistani super app where households book and pay for home services, health appointments, bills and tutoring. This project is a web app that checks payments for fraud risk. A user logs in, chooses a service, makes a simulated payment, and a machine learning model reports whether the payment looks authentic or needs review.

Live demo: https://first-hackathon-cep5hxxck7nlmzp36xwnau.streamlit.app/

Features
Register and login (passwords hashed with bcrypt)
Service cards loaded from data/clean/services.csv
Simulated payment (no real money, no account or PIN required)
Fraud check using LogisticRegression on payment method, channel and payment hour
Payment and prediction history for each user
Tech Stack

Python, Streamlit, scikit-learn, pandas, SQLAlchemy, SQLite, bcrypt, joblib, pytest

Setup (Windows)
powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py

Environment variable: DATABASE_URL (default sqlite:///local.db). Never commit real values.

Model
Data: Sahulat Data Pack (synthetic). payments.csv and bookings.csv are joined on booking_id.
Features: payment method, channel and payment hour. Amount, quoted price and their difference were removed because they revealed the fraud label (data leakage).
Models: LogisticRegression and RandomForest, both with class_weight="balanced", compared with 5-fold stratified cross-validation using PR-AUC.
Selected model: LogisticRegression, saved to ml/model.joblib.
Measure	Value
Random baseline (PR-AUC)	0.0116
LogisticRegression, 5-fold mean	0.0182 ± 0.0106
RandomForest, 5-fold mean	0.0148 ± 0.0058
LogisticRegression, held-out test	0.0244

The signal is weak. This is a baseline, not production accuracy. The model's purpose is to prioritise payments for human review.

To retrain the model: .\.venv\Scripts\python.exe ml\train.py

Testing
pytest (tests/test_cases.py): 6 tests, all passing (6/6). Details in docs/test_table.md.
Persistence check: tests/check_persistence.py confirms data survives an app restart.
Log sample: docs/log_sample.txt.
Limitations
The data is synthetic, not real payments.
Payment is simulated; there is no bank or wallet API.
The deployed demo uses SQLite, so data can reset on redeploy. PostgreSQL is planned for production.
AI Tools Used

Codex (step-by-step code generation) and Gemini (architecture diagram). All code was run and checked by the author.

Architecture

Browser → Streamlit UI (app.py) → Backend (backend/auth.py, predict.py, db.py, logger.py) → SQLite and logs/app.log. Model: ml/model.joblib, trained offline with ml/train.py.
