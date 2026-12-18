from fastapi import APIRouter

from app.modules.auth.router import router as auth_router
from app.modules.bookings.router import (
    compat_router as bookings_compat_router,
    router as bookings_router,
)
from app.modules.catalog.router import router as catalog_router
from app.modules.payments.router import (
    compat_router as payments_compat_router,
    router as payments_router,
)


versioned_router = APIRouter(prefix="/api/v1")
versioned_router.include_router(auth_router)
versioned_router.include_router(catalog_router)
versioned_router.include_router(bookings_router)
versioned_router.include_router(payments_router)

compat_router = APIRouter()
compat_router.include_router(catalog_router)
compat_router.include_router(bookings_compat_router)
compat_router.include_router(payments_compat_router)
