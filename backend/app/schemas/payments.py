"""Request schemas for payments."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_MONEY = Decimal("10000000")


class AllocationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rent_due_id: int
    amount: Decimal = Field(gt=0, le=MAX_MONEY)


class PaymentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agreement_id: int
    payment_date_ad: date
    allocations: list[AllocationIn] = Field(min_length=1, max_length=12)
    note: str | None = Field(default=None, max_length=300)


class PaymentVoid(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=300)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("reason is required")
        return text
