"""User registration and login helpers."""

import bcrypt
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from backend.db import User, get_session
from backend.logger import logger


def register(username: str, password: str) -> User:
    """Create a user with a bcrypt password hash."""
    if not isinstance(username, str) or not username.strip():
        logger.warning("register_failed reason=invalid_username")
        raise ValueError("Username must not be empty.")
    if not isinstance(password, str) or not password:
        logger.warning("register_failed reason=invalid_password")
        raise ValueError("Password must not be empty.")

    username = username.strip()
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        logger.warning("register_failed reason=password_too_long")
        raise ValueError("Password must be 72 UTF-8 bytes or fewer for bcrypt.")

    password_hash = bcrypt.hashpw(password_bytes, bcrypt.gensalt()).decode("utf-8")
    with get_session() as session:
        try:
            existing_user = session.scalar(select(User).where(User.username == username))
        except SQLAlchemyError as error:
            logger.error("registration_error error_type=%s", type(error).__name__)
            raise
        if existing_user is not None:
            logger.warning("register_failed reason=duplicate_username")
            raise ValueError("Username already exists.")

        user = User(username=username, password_hash=password_hash)
        session.add(user)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            if session.scalar(select(User).where(User.username == username)) is not None:
                logger.warning("register_failed reason=duplicate_username")
                raise ValueError("Username already exists.") from None
            logger.error("registration_error error_type=IntegrityError")
            raise
        except SQLAlchemyError as error:
            session.rollback()
            logger.error("registration_error error_type=%s", type(error).__name__)
            raise

        logger.info("register_success user_id=%s", user.id)
        return user


def login(username: str, password: str) -> User | None:
    """Return a user only when the supplied password matches its bcrypt hash."""
    if not isinstance(username, str) or not username.strip():
        logger.warning("login_failure reason=invalid_username")
        return None
    if not isinstance(password, str) or not password:
        logger.warning("login_failure reason=invalid_password")
        return None

    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        logger.warning("login_failure reason=invalid_password")
        return None

    with get_session() as session:
        try:
            user = session.scalar(select(User).where(User.username == username.strip()))
        except SQLAlchemyError as error:
            logger.error("login_error error_type=%s", type(error).__name__)
            raise
        if user is None:
            logger.warning("login_failure reason=unknown_user")
            return None

        try:
            password_matches = bcrypt.checkpw(
                password_bytes,
                user.password_hash.encode("utf-8"),
            )
        except ValueError:
            logger.error("login_error user_id=%s error_type=InvalidPasswordHash", user.id)
            return None

        if not password_matches:
            logger.warning("login_failure user_id=%s", user.id)
            return None

        logger.info("login_success user_id=%s", user.id)
        return user
