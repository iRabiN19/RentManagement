"""Request schema for the pairing claim endpoint."""

from pydantic import BaseModel, Field

PAIRING_CODE_LENGTH = 6


class PairingClaimRequest(BaseModel):
    code: str = Field(min_length=PAIRING_CODE_LENGTH, max_length=PAIRING_CODE_LENGTH)
    device_name: str = Field(min_length=1, max_length=120)
