"""Request schemas for properties and units. Extra fields are rejected."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PropertyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    address: str | None = None
    notes: str | None = None


class PropertyUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=120)
    address: str | None = None
    notes: str | None = None


class UnitCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str = Field(min_length=1, max_length=40)
    unit_type: Literal["flat", "house", "shop"]
    floor: str | None = Field(default=None, max_length=40)
    notes: str | None = None


class UnitUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str | None = Field(default=None, min_length=1, max_length=40)
    unit_type: Literal["flat", "house", "shop"] | None = None
    floor: str | None = Field(default=None, max_length=40)
    notes: str | None = None
