"""Request schemas for meter readings."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ReadingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agreement_id: int
    bs_year: int
    bs_month: int
    new_reading: Decimal = Field(ge=0)


class ReadingCorrect(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_reading: Decimal = Field(ge=0)
    reason: str = Field(min_length=1, max_length=300)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("reason is required")
        return text
