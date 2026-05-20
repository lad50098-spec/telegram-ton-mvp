import hashlib
import hmac
import json
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl


@dataclass(frozen=True)
class TelegramWebAppUser:
    id: int
    first_name: str | None = None
    last_name: str | None = None
    username: str | None = None
    language_code: str | None = None
    is_premium: bool | None = None


@dataclass(frozen=True)
class ValidatedInitData:
    user: TelegramWebAppUser
    auth_date: int
    raw: dict[str, str]


class InitDataValidationError(Exception):
    pass


def validate_init_data(init_data: str, bot_token: str, max_age_seconds: int = 86400) -> ValidatedInitData:
    if not init_data or not bot_token:
        raise InitDataValidationError("Missing init data or bot token")

    parsed = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = parsed.pop("hash", None)
    if not received_hash:
        raise InitDataValidationError("Missing hash")

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(
        b"WebAppData",
        bot_token.encode(),
        hashlib.sha256,
    ).digest()
    calculated_hash = hmac.new(
        secret_key,
        data_check_string.encode(),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(calculated_hash, received_hash):
        raise InitDataValidationError("Invalid signature")

    auth_date_raw = parsed.get("auth_date")
    if not auth_date_raw:
        raise InitDataValidationError("Missing auth_date")

    try:
        auth_date = int(auth_date_raw)
    except ValueError as exc:
        raise InitDataValidationError("Invalid auth_date") from exc

    if time.time() - auth_date > max_age_seconds:
        raise InitDataValidationError("Init data expired")

    user_raw = parsed.get("user")
    if not user_raw:
        raise InitDataValidationError("Missing user")

    try:
        user_dict = json.loads(user_raw)
    except json.JSONDecodeError as exc:
        raise InitDataValidationError("Invalid user payload") from exc

    try:
        user_id = int(user_dict["id"])
    except (KeyError, TypeError, ValueError) as exc:
        raise InitDataValidationError("Invalid user id") from exc

    user = TelegramWebAppUser(
        id=user_id,
        first_name=user_dict.get("first_name"),
        last_name=user_dict.get("last_name"),
        username=user_dict.get("username"),
        language_code=user_dict.get("language_code"),
        is_premium=user_dict.get("is_premium"),
    )

    return ValidatedInitData(user=user, auth_date=auth_date, raw=parsed)
