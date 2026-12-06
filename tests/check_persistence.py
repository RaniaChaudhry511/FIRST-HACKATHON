"""Verify that a prediction remains available in a later process."""

import argparse
import secrets
import sys
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.auth import register
from backend.db import Payment, Prediction, ServiceRequest, get_session, init_db
from backend.predict import ALLOWED_CHANNELS, ALLOWED_METHODS, predict_payment


def create_prediction() -> None:
    init_db()
    user = register(
        username=f"persistence-check-{uuid4().hex}",
        password=secrets.token_urlsafe(24),
    )
    method = sorted(ALLOWED_METHODS)[0]
    channel = sorted(ALLOWED_CHANNELS)[0]

    with get_session() as session:
        with session.begin():
            service_request = ServiceRequest(
                user_id=user.id,
                service_id="persistence-check",
                service_name="Persistence check",
                area="Test area",
                requested_date=date.today(),
                quoted_price_pkr=1500,
            )
            session.add(service_request)
            session.flush()

            payment = Payment(
                user_id=user.id,
                service_request_id=service_request.id,
                amount_pkr=1500,
                method=method,
            )
            session.add(payment)
            session.flush()
            payment_id = payment.id

    result = predict_payment(
        user_id=user.id,
        payment_id=payment_id,
        method=method,
        channel=channel,
        paid_at=datetime.now(),
    )
    print(
        "Step A saved:",
        f"user_id={user.id}",
        f"payment_id={payment_id}",
        f"fraud_probability={result['fraud_probability']:.6f}",
        f"is_fraud_predicted={result['is_fraud_predicted']}",
    )
    print(f"Run Step B in a new process with user_id={user.id}.")


def read_prediction(user_id: int) -> None:
    init_db()
    with get_session() as session:
        prediction = session.scalar(
            select(Prediction)
            .where(Prediction.user_id == user_id)
            .order_by(Prediction.id.desc())
            .limit(1)
        )
        if prediction is None:
            raise LookupError(f"No saved prediction found for user_id={user_id}.")

        print(
            "Step B read back:",
            f"prediction_id={prediction.id}",
            f"user_id={prediction.user_id}",
            f"payment_id={prediction.payment_id}",
            f"fraud_probability={prediction.fraud_probability:.6f}",
            f"is_fraud_predicted={prediction.is_fraud_predicted}",
            f"model_name={prediction.model_name}",
            f"created_at={prediction.created_at}",
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("write", help="register a user and save one prediction")
    read_parser = commands.add_parser("read", help="read a user's latest saved prediction")
    read_parser.add_argument("user_id", type=int)
    arguments = parser.parse_args()

    if arguments.action == "write":
        create_prediction()
    else:
        read_prediction(arguments.user_id)


if __name__ == "__main__":
    main()
