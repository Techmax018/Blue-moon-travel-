from datetime import date
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ContactRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=32)
    message: str = Field(min_length=10, max_length=5000)
    destination_id: UUID | None = None


class TravelerInput(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)


class BookingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    package_id: UUID
    start_date: date
    end_date: date
    travelers: list[TravelerInput] = Field(min_length=1, max_length=20)
    special_requests: str | None = Field(default=None, max_length=3000)

    @model_validator(mode="after")
    def validate_dates_and_travelers(self):
        if self.start_date < date.today():
            raise ValueError("The departure date must be today or later.")
        if self.end_date < self.start_date:
            raise ValueError("The return date must be on or after departure.")
        return self


class PaymentInitiateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    booking_id: UUID
    phone_number: str = Field(min_length=9, max_length=20, pattern=r"^[+0-9 ()-]+$")


class PayHeroCallbackDetails(BaseModel):
    model_config = ConfigDict(extra="allow")

    User_Reference: str = Field(min_length=1, max_length=100)
    Transaction_Reference: str | None = Field(default=None, max_length=160)
    MPESA_Reference: str | None = Field(default=None, max_length=80)
    Amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)


class PayHeroCallbackRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    status: bool | str
    response: PayHeroCallbackDetails
    sent_at: str | None = Field(default=None, max_length=100)


class DestinationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=10000)
    country: str = Field(min_length=2, max_length=100)
    category: str = Field(default="Destination", max_length=80)
    city: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=200)
    hero_image_url: str | None = Field(default=None, max_length=2048)
    gallery_images: list[str] = Field(default_factory=list, max_length=30)
    is_published: bool = False
    is_sample: bool = False


class DestinationPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    slug: str | None = Field(default=None, min_length=2, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=10000)
    country: str | None = Field(default=None, min_length=2, max_length=100)
    category: str | None = Field(default=None, max_length=80)
    city: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=200)
    hero_image_url: str | None = Field(default=None, max_length=2048)
    gallery_images: list[str] | None = Field(default=None, max_length=30)
    is_published: bool | None = None
    is_sample: bool | None = None


class PackageInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    destination_id: UUID
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=10000)
    category: str = Field(default="Travel", max_length=80)
    duration: int = Field(gt=0, le=365)
    nights: int | None = Field(default=None, ge=0, le=365)
    price: Decimal = Field(ge=0, le=100000000, max_digits=12, decimal_places=2)
    currency: str = Field(default="KES", pattern=r"^[A-Z]{3}$")
    featured_image_url: str | None = Field(default=None, max_length=2048)
    gallery_images: list[str] = Field(default_factory=list, max_length=30)
    itinerary: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    inclusions: list[str] = Field(default_factory=list, max_length=100)
    exclusions: list[str] = Field(default_factory=list, max_length=100)
    max_travelers: int = Field(default=20, gt=0, le=20)
    is_available: bool = True
    is_featured: bool = False
    is_published: bool = False
    is_sample: bool = False


class PackagePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    destination_id: UUID | None = None
    slug: str | None = Field(default=None, min_length=2, max_length=120, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=10000)
    category: str | None = Field(default=None, max_length=80)
    duration: int | None = Field(default=None, gt=0, le=365)
    nights: int | None = Field(default=None, ge=0, le=365)
    price: Decimal | None = Field(default=None, ge=0, le=100000000, max_digits=12, decimal_places=2)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    featured_image_url: str | None = Field(default=None, max_length=2048)
    gallery_images: list[str] | None = Field(default=None, max_length=30)
    itinerary: list[dict[str, Any]] | None = Field(default=None, max_length=100)
    inclusions: list[str] | None = Field(default=None, max_length=100)
    exclusions: list[str] | None = Field(default=None, max_length=100)
    max_travelers: int | None = Field(default=None, gt=0, le=20)
    is_available: bool | None = None
    is_featured: bool | None = None
    is_published: bool | None = None
    is_sample: bool | None = None


class ContactStatusUpdate(BaseModel):
    status: str = Field(pattern=r"^(new|in_progress|closed)$")


