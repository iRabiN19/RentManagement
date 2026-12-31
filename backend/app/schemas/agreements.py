"""Request schemas for agreements. Extra fields (rent, status, ids on edit) are rejected."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MAX_MONEY = Decimal("10000000")


class AgreementCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tenant_id: int
    unit_id: int
    start_date_ad: date
    monthly_rent: Decimal = Field(gt=0, le=MAX_MONEY)
    due_day_bs: int = Field(ge=1, le=30)
    deposit_amount: Decimal = Field(default=Decimal("0"), ge=0, le=MAX_MONEY)
    opening_direction: Literal["owes", "credit"] | None = None
    opening_amount: Decimal = Field(default=Decimal("0"), ge=0, le=MAX_MONEY)
    opening_note: str | None = None
    electricity_enabled: bool = False
    electricity_start_reading: Decimal | None = Field(default=None, ge=0)
    water_enabled: bool = False
    water_amount: Decimal = Field(default=Decimal("0"), ge=0, le=MAX_MONEY)
    waste_enabled: bool = False
    waste_amount: Decimal = Field(default=Decimal("0"), ge=0, le=MAX_MONEY)


class AgreementUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    due_day_bs: int | None = Field(default=None, ge=1, le=30)
    deposit_amount: Decimal | None = Field(default=None, ge=0, le=MAX_MONEY)
    water_enabled: bool | None = None
    water_amount: Decimal | None = Field(default=None, ge=0, le=MAX_MONEY)
    waste_enabled: bool | None = None
    waste_amount: Decimal | None = Field(default=None, ge=0, le=MAX_MONEY)
    electricity_enabled: bool | None = None
    electricity_start_reading: Decimal | None = Field(default=None, ge=0)


class AgreementTerminate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    end_date_ad: date
    reason: str | None = Field(default=None, max_length=300)
