import httpx

from app.core.config import settings

PAYHERO_API_URL = "https://backend.payhero.co.ke/api/v2"


class PayHeroError(Exception):
    pass


class PayHeroConfigurationError(PayHeroError):
    pass


class PayHeroRequestError(PayHeroError):
    pass


class PayHeroRejectedError(PayHeroError):
    pass


def _authorization_header() -> str:
    token = settings.payhero_basic_auth_token.strip()
    if not token:
        raise PayHeroConfigurationError("PayHero Basic Auth token is not configured.")
    return token if token.lower().startswith("basic ") else f"Basic {token}"


def validate_payhero_configuration() -> tuple[int, str, str]:
    _authorization_header()
    try:
        channel_id = int(settings.payhero_channel_id)
    except ValueError as error:
        raise PayHeroConfigurationError("A valid PayHero channel ID is not configured.") from error
    if channel_id < 1:
        raise PayHeroConfigurationError("A valid PayHero channel ID is not configured.")

    callback_url = settings.payhero_callback_url
    return_url = settings.payhero_return_url
    if not callback_url.startswith("https://"):
        raise PayHeroConfigurationError("The PayHero callback URL must use HTTPS.")
    if not return_url.startswith("https://"):
        raise PayHeroConfigurationError("The customer return URL must use HTTPS.")
    return channel_id, callback_url, return_url


def initiate_stk_push(
    *,
    amount: int,
    phone_number: str,
    channel_id: int,
    external_reference: str,
    callback_url: str,
) -> dict:
    headers = {
        "Authorization": _authorization_header(),
        "Content-Type": "application/json",
    }
    payload = {
        "amount": amount,
        "phone_number": phone_number,
        "channel_id": channel_id,
        "provider": "m-pesa",
        "external_reference": external_reference,
        "callback_url": callback_url,
    }

    try:
        response = httpx.post(
            f"{PAYHERO_API_URL}/payments",
            headers=headers,
            json=payload,
            timeout=20,
        )
    except httpx.TimeoutException as error:
        raise PayHeroRequestError("PayHero did not respond before the payment request timed out.") from error
    except httpx.RequestError as error:
        raise PayHeroRequestError("PayHero could not be reached.") from error

    if response.status_code in {408, 409, 425, 429}:
        raise PayHeroRequestError("PayHero could not confirm the M-Pesa request.")
    if 400 <= response.status_code < 500:
        raise PayHeroRejectedError("PayHero rejected the M-Pesa request.")
    if response.status_code >= 500:
        raise PayHeroRequestError("PayHero could not confirm the M-Pesa request.")

    try:
        result = response.json()
    except ValueError as error:
        raise PayHeroRequestError("PayHero returned an invalid response.") from error
    if not isinstance(result, dict):
        raise PayHeroRequestError("PayHero returned an invalid response.")
    if isinstance(result.get("data"), dict):
        result = {**result["data"], "success": result.get("success", result["data"].get("success"))}
    return result


def get_transaction_status(reference: str) -> dict | None:
    try:
        response = httpx.get(
            f"{PAYHERO_API_URL}/transaction-status",
            headers={"Authorization": _authorization_header()},
            params={"reference": reference},
            timeout=10,
        )
    except httpx.RequestError as error:
        raise PayHeroRequestError("PayHero transaction status could not be checked.") from error

    if response.status_code == 404:
        return None
    if not response.is_success:
        raise PayHeroRequestError("PayHero transaction status could not be checked.")
    try:
        result = response.json()
    except ValueError as error:
        raise PayHeroRequestError("PayHero returned an invalid transaction status.") from error
    if not isinstance(result, dict):
        raise PayHeroRequestError("PayHero returned an invalid transaction status.")
    return result
