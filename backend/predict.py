"""Run fraud predictions and save them against an existing payment."""

from datetime import datetime
from math import isfinite
from numbers import Real
from pathlib import Path

import joblib
import pandas as pd
from sqlalchemy.exc import SQLAlchemyError

from backend.db import Payment, Prediction, get_session
from backend.logger import logger


MODEL_PATH = Path(__file__).resolve().parents[1] / "ml" / "model.joblib"
model = joblib.load(MODEL_PATH)
MODEL_INPUT_COLUMNS = tuple(model.feature_names_in_.tolist())
if set(MODEL_INPUT_COLUMNS) != {"method", "channel", "payment_hour"}:
    raise RuntimeError(f"Unexpected model input columns: {MODEL_INPUT_COLUMNS}")

preprocessor = model.named_steps["preprocessor"]
categorical_encoder = preprocessor.named_transformers_["categorical"]
categorical_columns = preprocessor.transformers_[1][2]
allowed_categories = {
    column: frozenset(str(value) for value in categories)
    for column, categories in zip(categorical_columns, categorical_encoder.categories_)
}
ALLOWED_METHODS = allowed_categories["method"]
ALLOWED_CHANNELS = allowed_categories["channel"]

# A probability of 0.5 or greater is classified as fraud.
FRAUD_THRESHOLD = 0.5
MODEL_NAME = type(model.named_steps["classifier"]).__name__


def _parse_datetime(value: datetime | str) -> datetime:
    if isinstance(value, datetime) and not pd.isna(value):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError as error:
            raise ValueError("paid_at must be a valid datetime.") from error
    raise ValueError("paid_at must be a datetime or an ISO-formatted datetime string.")


def predict_payment(
    user_id: int,
    payment_id: int,
    method: str,
    channel: str,
    paid_at: datetime | str,
) -> dict[str, float | bool]:
    """Predict and save a payment result linked to the user's existing payment."""
    if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
        logger.warning("prediction_failed reason=invalid_user_id")
        raise ValueError("user_id must be a positive integer.")
    if not isinstance(payment_id, int) or isinstance(payment_id, bool) or payment_id <= 0:
        logger.warning("prediction_failed user_id=%s reason=invalid_payment_id", user_id)
        raise ValueError("payment_id must be a positive integer.")
    if not isinstance(method, str) or method not in ALLOWED_METHODS:
        logger.warning("prediction_failed user_id=%s reason=invalid_method", user_id)
        raise ValueError(f"method must be one of: {', '.join(sorted(ALLOWED_METHODS))}.")
    if not isinstance(channel, str) or channel not in ALLOWED_CHANNELS:
        logger.warning("prediction_failed user_id=%s reason=invalid_channel", user_id)
        raise ValueError(f"channel must be one of: {', '.join(sorted(ALLOWED_CHANNELS))}.")
    try:
        parsed_paid_at = _parse_datetime(paid_at)
    except ValueError:
        logger.warning("prediction_failed user_id=%s reason=invalid_paid_at", user_id)
        raise

    model_input = {
        "method": method,
        "channel": channel,
        "payment_hour": parsed_paid_at.hour,
    }
    features = pd.DataFrame(
        [{column: model_input[column] for column in MODEL_INPUT_COLUMNS}],
        columns=MODEL_INPUT_COLUMNS,
    )
    with get_session() as session:
        try:
            payment = session.get(Payment, payment_id)
        except SQLAlchemyError as error:
            logger.error(
                "prediction_lookup_error user_id=%s error_type=%s",
                user_id,
                type(error).__name__,
            )
            raise
        if payment is None or payment.user_id != user_id:
            logger.warning(
                "prediction_failed user_id=%s reason=payment_not_found",
                user_id,
            )
            raise ValueError("Payment was not found for this user.")
        amount_pkr = payment.amount_pkr
        if (
            amount_pkr is None
            or isinstance(amount_pkr, bool)
            or not isinstance(amount_pkr, Real)
            or not isfinite(amount_pkr)
            or amount_pkr <= 0
        ):
            logger.warning(
                "prediction_rejected user_id=%s payment_id=%s",
                user_id,
                payment_id,
            )
            raise ValueError("Amount must be a positive number")
        if payment.method != method:
            logger.warning("prediction_failed user_id=%s reason=payment_method_mismatch", user_id)
            raise ValueError("method must match the existing payment.")

        try:
            fraud_probability = float(model.predict_proba(features)[0, 1])
        except (TypeError, ValueError) as error:
            logger.error(
                "prediction_error user_id=%s error_type=%s",
                user_id,
                type(error).__name__,
            )
            raise
        if not isfinite(fraud_probability) or not 0 <= fraud_probability <= 1:
            logger.error("prediction_error user_id=%s reason=invalid_probability", user_id)
            raise RuntimeError("The model returned an invalid fraud probability.")

        is_fraud_predicted = fraud_probability >= FRAUD_THRESHOLD
        prediction = Prediction(
            user_id=user_id,
            payment_id=payment_id,
            fraud_probability=fraud_probability,
            is_fraud_predicted=is_fraud_predicted,
            model_name=MODEL_NAME,
        )
        session.add(prediction)
        try:
            session.commit()
        except SQLAlchemyError as error:
            session.rollback()
            logger.error(
                "prediction_save_error user_id=%s error_type=%s",
                user_id,
                type(error).__name__,
            )
            raise

        logger.info(
            "prediction_made user_id=%s prediction_id=%s",
            user_id,
            prediction.id,
        )

    return {
        "fraud_probability": fraud_probability,
        "is_fraud_predicted": is_fraud_predicted,
    }
