from fastapi import APIRouter, HTTPException, status

router = APIRouter()


@router.post("/initiate", status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
def initiate_payment():
    raise HTTPException(
        status_code=503,
        detail="PayHero is not enabled. Configure and verify the merchant API and webhook contract before accepting payments.",
    )
