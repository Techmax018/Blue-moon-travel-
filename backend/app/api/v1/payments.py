import re
from decimal import Decimal, InvalidOperation
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, status
from httpx import HTTPError
from postgrest.exceptions import APIError

from app.core.database import get_supabase
from app.core.payhero import (
    PayHeroConfigurationError,
    PayHeroRejectedError,
    PayHeroRequestError,
    get_transaction_status,
    initiate_stk_push,
    validate_payhero_configuration,
)
from app.core.security import get_current_user
from app.schemas import PayHeroCallbackRequest, PaymentInitiateRequest

router = APIRouter()


def _first_record(data):
    return data[0] if isinstance(data, list) and data else data


def _normalize_phone(phone_number: str) -> str:
    digits = re.sub(r"\D", "", phone_number)
    if digits.startswith("0") and len(digits) == 10:
        return f"254{digits[1:]}"
    if digits.startswith("254") and len(digits) == 12:
        return digits
    if len(digits) == 9 and digits.startswith(("7", "1")):
        return f"254{digits}"
    raise HTTPException(status_code=422, detail="Enter a valid Kenyan M-Pesa phone number.")


def _payment_result(data):
    result = _first_record(data)
    return result if isinstance(result, dict) else None


def _reconcile_payment(payment: dict) -> dict:
    reference = payment.get("provider_reference")
    if not reference:
        return payment
    try:
        provider_result = get_transaction_status(reference)
    except PayHeroConfigurationError as error:
        raise HTTPException(status_code=503, detail="PayHero is not fully configured.") from error
    except PayHeroRequestError as error:
        raise HTTPException(status_code=503, detail="Unable to check payment status with PayHero.") from error

    if not provider_result:
        return payment

    if isinstance(provider_result.get("data"), dict):
        provider_result = provider_result["data"]
    provider_status = str(provider_result.get("status", "")).upper()
    if provider_status == "QUEUED":
        return payment
    if provider_status not in {"SUCCESS", "FAILED", "CANCELLED"}:
        return payment

    result_reference = str(
        provider_result.get("reference")
        or provider_result.get("provider_reference")
        or provider_result.get("Transaction_Reference")
        or ""
    )
    if result_reference != reference:
        raise HTTPException(status_code=409, detail="PayHero returned a mismatched transaction reference.")
    if str(provider_result.get("external_reference", "")) != payment.get("external_reference"):
        raise HTTPException(status_code=409, detail="PayHero returned a mismatched booking reference.")
    if str(provider_result.get("provider", "")).lower() != "m-pesa":
        raise HTTPException(status_code=409, detail="PayHero returned a different payment provider.")
    if str(provider_result.get("currency", "KES")).upper() != "KES":
        raise HTTPException(status_code=409, detail="PayHero returned a different payment currency.")
    try:
        provider_amount = Decimal(str(provider_result["amount"]))
        payment_amount = Decimal(str(payment["amount"]))
    except (KeyError, InvalidOperation) as error:
        raise HTTPException(status_code=502, detail="PayHero returned an invalid payment amount.") from error
    if provider_amount != payment_amount:
        raise HTTPException(status_code=409, detail="PayHero payment amount does not match the booking.")

    payment_status = {
        "SUCCESS": "successful",
        "FAILED": "failed",
        "CANCELLED": "cancelled",
    }[provider_status]
    mpesa_reference = (
        provider_result.get("third_party_reference")
        or provider_result.get("payment_reference")
        or provider_result.get("MPESA_Reference")
        or provider_result.get("mpesa_reference")
        or ""
    )
    try:
        result = (
            get_supabase()
            .rpc(
                "settle_verified_payhero_payment",
                {
                    "p_external_reference": payment["external_reference"],
                    "p_provider_reference": reference,
                    "p_status": payment_status,
                    "p_amount": str(provider_amount),
                    "p_event_id": f"{reference}:{provider_status}",
                    "p_event_payload": {
                        "status": provider_status,
                        "provider_reference": reference,
                        "mpesa_reference": mpesa_reference,
                    },
                },
            )
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to record the verified payment status.") from error
    settled = _payment_result(result.data)
    if not settled or settled.get("result") not in {"settled", "duplicate", "already_settled"}:
        raise HTTPException(status_code=409, detail="The verified payment did not match this booking.")
    return settled.get("payment") or payment


def _payment_for_user(payment_id: UUID, user_id: str) -> dict:
    try:
        result = (
            get_supabase()
            .table("payments")
            .select("id, booking_id, user_id, provider, external_reference, provider_reference, amount, currency, status, created_at")
            .eq("id", str(payment_id))
            .eq("user_id", user_id)
            .maybe_single()
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to load payment status.") from error
    if not result.data:
        raise HTTPException(status_code=404, detail="Payment not found.")
    return result.data


@router.post("/initiate", status_code=status.HTTP_202_ACCEPTED)
def initiate_payment(
    payload: PaymentInitiateRequest,
    user=Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    if not idempotency_key or not 1 <= len(idempotency_key.strip()) <= 100:
        raise HTTPException(status_code=400, detail="A valid Idempotency-Key header is required.")
    try:
        channel_id, callback_url, return_url = validate_payhero_configuration()
    except PayHeroConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    phone_number = _normalize_phone(payload.phone_number)
    external_reference = f"BM-PY-{uuid4().hex.upper()}"
    try:
        result = (
            get_supabase()
            .rpc(
                "start_payhero_payment",
                {
                    "p_booking_id": str(payload.booking_id),
                    "p_user_id": user["id"],
                    "p_external_reference": external_reference,
                    "p_idempotency_key": idempotency_key.strip(),
                },
            )
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to prepare the booking payment.") from error

    allocation = _payment_result(result.data)
    if not allocation:
        raise HTTPException(status_code=503, detail="The payment service returned no payment record.")
    outcome = allocation.get("result")
    payment = allocation.get("payment")
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Booking not found.")
    if outcome == "not_payable":
        raise HTTPException(status_code=409, detail="This booking is not eligible for M-Pesa checkout.")
    if outcome == "already_open":
        raise HTTPException(
            status_code=409,
            detail="A payment is already pending for this booking. Check its status before trying again.",
        )
    if outcome == "invalid_request" or not payment:
        raise HTTPException(status_code=400, detail="The payment request is invalid.")
    if outcome == "idempotent":
        if payment.get("provider_reference"):
            try:
                booking_result = (
                    get_supabase()
                    .table("bookings")
                    .select("booking_reference")
                    .eq("id", payment["booking_id"])
                    .eq("user_id", user["id"])
                    .maybe_single()
                    .execute()
                )
            except (APIError, HTTPError) as error:
                raise HTTPException(status_code=503, detail="Unable to load booking details.") from error
            return {
                "success": True,
                "data": {
                    "payment_id": payment["id"],
                    "booking_id": payment["booking_id"],
                    "booking_reference": booking_result.data["booking_reference"] if booking_result.data else None,
                    "provider_reference": payment["provider_reference"],
                    "status": payment["status"],
                    "return_url": return_url,
                },
            }
        raise HTTPException(
            status_code=409,
            detail="The previous payment request is still being processed. Check its status before retrying.",
        )

    try:
        amount = Decimal(str(payment["amount"]))
    except (KeyError, InvalidOperation) as error:
        raise HTTPException(status_code=503, detail="The booking has an invalid payment amount.") from error
    if payment.get("currency") != "KES" or amount <= 0 or amount != amount.to_integral_value():
        raise HTTPException(status_code=409, detail="M-Pesa checkout requires a whole-number KES booking amount.")

    try:
        provider_response = initiate_stk_push(
            amount=int(amount),
            phone_number=phone_number,
            channel_id=channel_id,
            external_reference=payment["external_reference"],
            callback_url=callback_url,
        )
    except PayHeroRejectedError as error:
        try:
            get_supabase().rpc(
                "fail_payhero_payment_attempt",
                {"p_external_reference": payment["external_reference"]},
            ).execute()
        except (APIError, HTTPError) as update_error:
            raise HTTPException(
                status_code=503,
                detail="PayHero rejected the request, but the payment attempt could not be updated.",
            ) from update_error
        raise HTTPException(status_code=502, detail=str(error)) from error
    except PayHeroConfigurationError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
    except PayHeroRequestError as error:
        raise HTTPException(
            status_code=502,
            detail="PayHero’s response is not confirmed. Check payment status before retrying.",
        ) from error

    provider_reference = str(
        provider_response.get("reference")
        or provider_response.get("Transaction_Reference")
        or ""
    ).strip()
    if provider_response.get("success") is not True or not provider_reference:
        raise HTTPException(
            status_code=502,
            detail="PayHero’s response is not confirmed. Check payment status before retrying.",
        )

    try:
        update_result = (
            get_supabase()
            .table("payments")
            .update({
                "provider_reference": provider_reference,
                "status": "processing",
            })
            .eq("id", payment["id"])
            .in_("status", ["pending", "processing"])
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(
            status_code=503,
            detail="The M-Pesa prompt was sent, but its reference could not be saved. Check payment status.",
        ) from error
    if update_result.data:
        payment_status = update_result.data[0].get("status", "processing")
    else:
        payment_status = _payment_for_user(UUID(payment["id"]), user["id"])["status"]

    try:
        booking_result = (
            get_supabase()
            .table("bookings")
            .select("booking_reference")
            .eq("id", payment["booking_id"])
            .eq("user_id", user["id"])
            .maybe_single()
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(
            status_code=503,
            detail="The payment prompt was sent, but the booking reference could not be loaded.",
        ) from error

    return {
        "success": True,
        "data": {
            "payment_id": payment["id"],
            "booking_id": payment["booking_id"],
            "booking_reference": booking_result.data["booking_reference"] if booking_result.data else None,
            "provider_reference": provider_reference,
            "status": payment_status,
            "return_url": return_url,
        },
    }


@router.post("/callback")
def payhero_callback(payload: PayHeroCallbackRequest):
    external_reference = payload.response.User_Reference.strip()
    try:
        result = (
            get_supabase()
            .table("payments")
            .select("id, booking_id, user_id, provider, external_reference, provider_reference, amount, currency, status, created_at")
            .eq("external_reference", external_reference)
            .eq("provider", "payhero")
            .maybe_single()
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to locate the PayHero payment.") from error
    if not result.data:
        raise HTTPException(status_code=404, detail="Payment reference not found.")

    payment = result.data
    reference = payment.get("provider_reference") or payload.response.Transaction_Reference
    if not reference:
        return {"success": True, "data": {"status": payment["status"]}}
    payment["provider_reference"] = reference
    settled_payment = _reconcile_payment(payment)
    return {"success": True, "data": {"status": settled_payment["status"]}}


@router.get("/booking/{booking_id}")
def payment_for_booking(booking_id: UUID, user=Depends(get_current_user)):
    try:
        booking_result = (
            get_supabase()
            .table("bookings")
            .select("id")
            .eq("id", str(booking_id))
            .eq("user_id", user["id"])
            .maybe_single()
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to load booking payment status.") from error
    if not booking_result.data:
        raise HTTPException(status_code=404, detail="Booking not found.")

    try:
        result = (
            get_supabase()
            .table("payments")
            .select("id, booking_id, user_id, provider, external_reference, provider_reference, amount, currency, status, created_at")
            .eq("booking_id", str(booking_id))
            .eq("user_id", user["id"])
            .order("created_at", desc=True)
            .limit(1)
            .execute()
        )
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to load payment status.") from error
    payment = result.data[0] if result.data else None
    if payment and payment["status"] == "processing":
        payment = _reconcile_payment(payment)
    return {"success": True, "data": payment}


@router.get("/{payment_id}")
def get_payment(payment_id: UUID, user=Depends(get_current_user)):
    payment = _payment_for_user(payment_id, user["id"])
    if payment["status"] == "processing":
        payment = _reconcile_payment(payment)
    return {"success": True, "data": payment}
