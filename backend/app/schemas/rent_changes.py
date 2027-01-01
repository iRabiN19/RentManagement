"""Request schemas for rent changes."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

MAX_MONEY = Decimal("10000000")


class RentChangeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    effective_bs_year: int
    effective_bs_month: int
    new_rent: Decimal = Field(gt=0, le=MAX_MONEY)
    reason: str | None = Field(default=None, max_length=300)
