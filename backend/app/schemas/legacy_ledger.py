"""Request schema for verifying a legacy ledger row."""

from pydantic import BaseModel, ConfigDict, Field


class LegacyLedgerUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verified_date_bs: str | None = Field(default=None, max_length=60)
    verified_rent: str | None = Field(default=None, max_length=80)
    verified_unit_reading: str | None = Field(default=None, max_length=80)
    verified_batti: str | None = Field(default=None, max_length=80)
    verified_fohor: str | None = Field(default=None, max_length=80)
