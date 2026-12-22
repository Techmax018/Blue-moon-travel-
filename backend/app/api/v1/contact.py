from fastapi import APIRouter, HTTPException, status
from httpx import HTTPError
from postgrest.exceptions import APIError

from app.core.database import get_supabase
from app.schemas import ContactRequest

router = APIRouter()


@router.post("", status_code=status.HTTP_201_CREATED)
def create_contact_message(payload: ContactRequest):
    row = {
        "name": payload.name.strip(),
        "email": payload.email.lower(),
        "phone": payload.phone.strip() if payload.phone else None,
        "message": payload.message.strip(),
        "destination_id": str(payload.destination_id) if payload.destination_id else None,
    }
    try:
        result = get_supabase().table("contact_messages").insert(row).execute()
    except (APIError, HTTPError) as error:
        raise HTTPException(status_code=503, detail="Unable to save the enquiry right now.") from error
    if not result.data:
        raise HTTPException(status_code=503, detail="The enquiry was not saved.")
    return {"success": True, "data": {"id": result.data[0]["id"]}, "message": "Enquiry received."}
