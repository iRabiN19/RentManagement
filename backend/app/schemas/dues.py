"""Request schemas for rent dues and discounts."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_MONEY = Decimal("10000000")


def _clean_reason(value: str) -> str:
    text = value.strip()
    if not text:
        raise ValueError("reason is required")
    return text


class DiscountCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: Decimal = Field(gt=0, le=MAX_MONEY)
    reason: str = Field(min_length=1, max_length=300)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        return _clean_reason(value)


class DiscountVoid(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=300)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        return _clean_reason(value)
