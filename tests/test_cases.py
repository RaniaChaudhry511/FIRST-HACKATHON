"""Focused tests for authentication and payment prediction."""

import os
from datetime import date, datetime

os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from sqlalchemy import select

from backend.auth import login, register
from backend.db import (
    Payment,
    Prediction,
    ServiceRequest,
    User,
    engine,
    get_session,
    init_db,
)
from backend.predict import (
    ALLOWED_CHANNELS,
    ALLOWED_METHODS,
    predict_payment,
)


METHOD = sorted(ALLOWED_METHODS)[0]
CHANNEL = sorted(ALLOWED_CHANNELS)[0]


@pytest.fixture(autouse=True)
def reset_test_database():
    assert engine.url.database == ":memory:"
    init_db()
    with get_session() as session:
        session.query(Prediction).delete()
        session.query(Payment).delete()
        session.query(ServiceRequest).delete()
        session.query(User).delete()
        session.commit()


def create_payment(
    user_id: int,
    amount_pkr: int,
    quoted_price_pkr: int,
    method: str = METHOD,
) -> int:
    with get_session() as session:
        service_request = ServiceRequest(
            user_id=user_id,
            service_id="test-service",
            service_name="Test Service",
            area="Test area",
            requested_date=date(2026, 1, 1),
            quoted_price_pkr=quoted_price_pkr,
        )
        session.add(service_request)
        session.flush()
        payment = Payment(
            user_id=user_id,
            service_request_id=service_request.id,
            amount_pkr=amount_pkr,
            method=method,
        )
        session.add(payment)
        session.commit()
        return payment.id


def make_prediction(user_id: int, payment_id: int, paid_at: datetime):
    return predict_payment(
        user_id,
        payment_id,
        METHOD,
        CHANNEL,
        paid_at,
    )


def test_t1_normal_payment_returns_and_saves_prediction():
    user = register("normal-test-user", "DemoOnlyPass1!")
    payment_id = create_payment(
        user.id,
        amount_pkr=3500,
        quoted_price_pkr=3000,
    )

    result = make_prediction(
        user.id,
        payment_id,
        datetime(2026, 1, 1, 12, 30),
    )

    assert 0 <= result["fraud_probability"] <= 1
    assert isinstance(result["is_fraud_predicted"], bool)
    with get_session() as session:
        saved = session.scalar(
            select(Prediction).where(Prediction.payment_id == payment_id)
        )
        assert saved is not None
        assert saved.fraud_probability == result["fraud_probability"]
        assert saved.is_fraud_predicted == result["is_fraud_predicted"]


def test_t2_invalid_negative_amount_is_rejected_without_saving():
    user = register("invalid-test-user", "DemoOnlyPass1!")
    payment_id = create_payment(
        user.id,
        amount_pkr=-1,
        quoted_price_pkr=2500,
    )
    error = None

    try:
        make_prediction(user.id, payment_id, datetime(2026, 1, 1, 12, 30))
    except ValueError as caught:
        error = caught

    with get_session() as session:
        saved_count = session.query(Prediction).filter_by(payment_id=payment_id).count()

    assert error is not None and saved_count == 0, (
        f"expected an amount error and zero saved predictions; "
        f"got error={error!r}, saved={saved_count}"
    )
    assert "amount" in str(error).lower()


def test_t3_service_minimum_amount_at_midnight_is_accepted():
    user = register("edge-test-user", "DemoOnlyPass1!")
    service_minimum = 2500
    payment_id = create_payment(
        user.id,
        amount_pkr=service_minimum,
        quoted_price_pkr=service_minimum,
    )
    paid_at = datetime(2026, 1, 1, 0, 0)

    result = make_prediction(user.id, payment_id, paid_at)

    assert paid_at.hour == 0
    assert 0 <= result["fraud_probability"] <= 1
    with get_session() as session:
        payment = session.get(Payment, payment_id)
        assert payment is not None
        service_request = session.get(ServiceRequest, payment.service_request_id)
        prediction = session.scalar(
            select(Prediction).where(Prediction.payment_id == payment_id)
        )
        assert service_request is not None
        assert payment.amount_pkr == service_request.quoted_price_pkr == service_minimum
        assert prediction is not None


def test_t4_login_rejects_wrong_password():
    register("login-test-user", "CorrectDemoPass1!")

    assert login("login-test-user", "WrongDemoPass1!") is None


def test_t5_duplicate_username_is_rejected():
    register("duplicate-test-user", "DemoOnlyPass1!")

    with pytest.raises(ValueError, match="Username already exists"):
        register("duplicate-test-user", "AnotherDemoPass1!")


def test_t6_history_isolated_to_the_selected_user():
    first_user = register("first-test-user", "DemoOnlyPass1!")
    second_user = register("second-test-user", "DemoOnlyPass1!")
    first_payment_id = create_payment(first_user.id, 3000, 3000)
    second_payment_id = create_payment(second_user.id, 2500, 2500)

    make_prediction(first_user.id, first_payment_id, datetime(2026, 1, 1, 9, 0))
    make_prediction(second_user.id, second_payment_id, datetime(2026, 1, 1, 10, 0))

    with get_session() as session:
        first_prediction_id = session.scalar(
            select(Prediction.id).where(Prediction.user_id == first_user.id)
        )
        second_history = session.execute(
            select(Prediction.id, Prediction.user_id)
            .join(Payment, Prediction.payment_id == Payment.id)
            .join(ServiceRequest, Payment.service_request_id == ServiceRequest.id)
            .where(Prediction.user_id == second_user.id)
        ).all()

    assert second_history
    assert first_prediction_id not in {row.id for row in second_history}
    assert {row.user_id for row in second_history} == {second_user.id}
