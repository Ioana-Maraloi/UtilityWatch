from uuid import UUID
from pydantic import BaseModel, Field


class AddressCreate(BaseModel):
    label: str = Field(min_length=1, max_length=50, examples=["Acasă"])
    address_text: str = Field(min_length=4, max_length=255, examples=["Strada Academiei 14, București"])
    sector: int | None = Field(default=None, ge=1, le=6)


class AddressResponse(BaseModel):
    id: UUID
    label: str
    address_text: str
    sector: int | None
    longitude: float
    latitude: float
