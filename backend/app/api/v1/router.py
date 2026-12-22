from fastapi import APIRouter

from app.api.v1 import admin, auth, bookings, catalog, contact, payments

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(catalog.destinations_router, prefix="/destinations", tags=["destinations"])
api_router.include_router(catalog.packages_router, prefix="/packages", tags=["packages"])
api_router.include_router(catalog.gallery_router, prefix="/gallery", tags=["gallery"])
api_router.include_router(catalog.testimonials_router, prefix="/testimonials", tags=["testimonials"])
api_router.include_router(bookings.router, prefix="/bookings", tags=["bookings"])
api_router.include_router(contact.router, prefix="/contact", tags=["contact"])
api_router.include_router(payments.router, prefix="/payments", tags=["payments"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
