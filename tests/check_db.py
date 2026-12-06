"""Insert and read back one sample row from each database table."""

import sys
from datetime import date
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.db import Payment, Prediction, ServiceRequest, User, get_session, init_db


def main() -> None:
    init_db()
    with get_session() as session:
        with session.begin():
            user = User(username=f"check-{uuid4().hex}", password_hash="test-only-hash")
            session.add(user)
            session.flush()

            service_request = ServiceRequest(
                user_id=user.id,
                service_id="test-service",
                service_name="Sample service",
                area="Test area",
                requested_date=date(2026, 1, 15),
                quoted_price_pkr=1500,
            )
            session.add(service_request)
            session.flush()

            payment = Payment(
                user_id=user.id,
                service_request_id=service_request.id,
                amount_pkr=1500,
                method="Test method",
            )
            session.add(payment)
            session.flush()

            prediction = Prediction(
                user_id=user.id,
                payment_id=payment.id,
                fraud_probability=0.05,
                is_fraud_predicted=False,
                model_name="test-model",
            )
            session.add(prediction)
            session.flush()

            user_id = user.id
            service_request_id = service_request.id
            payment_id = payment.id
            prediction_id = prediction.id

    with get_session() as session:
        user = session.get(User, user_id)
        service_request = session.get(ServiceRequest, service_request_id)
        payment = session.get(Payment, payment_id)
        prediction = session.get(Prediction, prediction_id)
        if any(record is None for record in (user, service_request, payment, prediction)):
            raise RuntimeError("Could not read back all inserted database records.")

        print("User:", user.id, user.username, user.created_at)
        print(
            "Service request:",
            service_request.id,
            service_request.user_id,
            service_request.service_id,
            service_request.service_name,
            service_request.area,
            service_request.requested_date,
            service_request.quoted_price_pkr,
            service_request.created_at,
        )
        print(
            "Payment:",
            payment.id,
            payment.user_id,
            payment.service_request_id,
            payment.amount_pkr,
            payment.method,
            payment.created_at,
        )
        print(
            "Prediction:",
            prediction.id,
            prediction.user_id,
            prediction.payment_id,
            prediction.fraud_probability,
            prediction.is_fraud_predicted,
            prediction.model_name,
            prediction.created_at,
        )


if __name__ == "__main__":
    main()
