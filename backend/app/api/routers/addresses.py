from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from geoalchemy2.shape import from_shape, to_shape
from shapely.geometry import Point

from app.db.session import get_db
from app.models.models import User, MonitoredAddress
from app.schemas.address import AddressCreate, AddressResponse
from app.api.routers.auth import get_current_user
from app.services.geocoding import geocode_bucharest_address

router = APIRouter(prefix="/api/addresses", tags=["Monitored Addresses"])


def _serialize_address(addr: MonitoredAddress) -> AddressResponse:
    point = to_shape(addr.location)
    return AddressResponse(
        id=addr.id,
        label=addr.label,
        address_text=addr.address_text,
        sector=addr.sector,
        longitude=point.x,
        latitude=point.y,
    )


@router.post("", response_model=AddressResponse, status_code=status.HTTP_201_CREATED)
async def create_monitored_address(
    payload: AddressCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    geocoded = await geocode_bucharest_address(payload.address_text)

    # IMPORTANT: In PostGIS / Shapely (SRID 4326), ordinea este (longitude, latitude) = (X, Y)
    pg_point = from_shape(Point(geocoded.longitude, geocoded.latitude), srid=4326)

    new_address = MonitoredAddress(
        user_id=current_user.id,
        label=payload.label.strip(),
        address_text=geocoded.matched_address,
        sector=payload.sector if payload.sector is not None else geocoded.sector,
        location=pg_point,
    )
    db.add(new_address)
    db.commit()
    db.refresh(new_address)
    return _serialize_address(new_address)


@router.get("", response_model=list[AddressResponse])
def list_my_addresses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    addresses = (
        db.query(MonitoredAddress)
        .filter(MonitoredAddress.user_id == current_user.id)
        .all()
    )
    return [_serialize_address(addr) for addr in addresses]


@router.delete("/{address_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_monitored_address(
    address_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    address = (
        db.query(MonitoredAddress)
        .filter(
            MonitoredAddress.id == address_id,
            MonitoredAddress.user_id == current_user.id,
        )
        .first()
    )
    if not address:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Adresa nu a fost gasita",
        )

    db.delete(address)
    db.commit()
