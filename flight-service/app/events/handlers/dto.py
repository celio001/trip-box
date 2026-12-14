from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

# column limits, so bad input is rejected here instead of failing in Postgres
MAX_INT = 2**31 - 1
MAX_BIGINT = 2**63 - 1


class CreateFlightRequest(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "flight_number": "TB1234",
                    "airline": "TripBox Air",
                    "origin": "GRU",
                    "destination": "REC",
                    "departure_at": "2027-01-10T08:00:00-03:00",
                    "arrival_at": "2027-01-10T11:10:00-03:00",
                    "total_seats": 180,
                    "price_cents": 45990,
                    "currency": "BRL",
                }
            ]
        },
    )

    flight_number: str = Field(min_length=1, max_length=10)
    airline: str = Field(min_length=1, max_length=50)
    origin: str = Field(pattern="^[A-Za-z]{3}$", description="IATA code")
    destination: str = Field(pattern="^[A-Za-z]{3}$", description="IATA code")
    departure_at: datetime = Field(description="ISO 8601 with timezone")
    arrival_at: datetime = Field(description="ISO 8601 with timezone")
    total_seats: int = Field(gt=0, le=MAX_INT)
    price_cents: int = Field(gt=0, le=MAX_BIGINT)
    currency: str = Field(default="BRL", pattern="^[A-Z]{3}$")


class FlightResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    flight_number: str
    airline: str
    origin: str
    destination: str
    departure_at: datetime
    arrival_at: datetime
    total_seats: int
    available_seats: int
    price_cents: int
    currency: str
    created_at: datetime
    updated_at: datetime


class ErrorResponse(BaseModel):
    detail: str
