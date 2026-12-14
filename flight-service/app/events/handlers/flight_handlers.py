from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.service.flight_service import (
    DuplicateFlightError,
    InvalidFlightError,
    create_flight,
)
from app.events.handlers.dto import CreateFlightRequest, ErrorResponse, FlightResponse
from app.infrastructure.conn_postgres import get_db
from app.infrastructure.logger import log

router = APIRouter(prefix="/flights", tags=["flights"])


@router.post(
    "",
    response_model=FlightResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a flight",
    description="Adds a flight to the catalog with every seat available.",
    responses={
        400: {"model": ErrorResponse, "description": "Business rule violated"},
        409: {
            "model": ErrorResponse,
            "description": "Same flight number and departure already exists",
        },
    },
)
def create_flight_handler(
    request: CreateFlightRequest,
    db: Annotated[Session, Depends(get_db)],
) -> FlightResponse:
    refused = log.with_event("flight-create", "failure").with_field(
        "flight.number", request.flight_number
    )
    try:
        flight = create_flight(db, **request.model_dump())
    except InvalidFlightError as error:
        refused.with_error(error, error_code="INVALID_FLIGHT").warn("invalid flight")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    except DuplicateFlightError as error:
        refused.with_error(error, error_code="DUPLICATE_FLIGHT").warn("flight already exists")
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"flight already exists: {error}"
        ) from error

    db.commit()
    response = FlightResponse.model_validate(flight)
    (
        log.with_event("flight-create", "success")
        .with_field("flight.id", response.id)
        .with_field("flight.number", response.flight_number)
        .with_field("flight.origin", response.origin)
        .with_field("flight.destination", response.destination)
        .info("flight created")
    )
    return response
