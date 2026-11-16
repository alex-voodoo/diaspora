import datetime

from telegram import User


def rounded_now() -> datetime.datetime:
    return datetime.datetime.now().replace(microsecond=0)


def db_format(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M:%S")


def log_format_user(user: User) -> str:
    return f"User {user.id} (@{user.username})" if user.username else f"User {user.id}"
