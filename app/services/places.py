import re
from dataclasses import dataclass
from statistics import median

from sqlalchemy import ColumnElement, Subquery, func, or_, select
from sqlalchemy.orm import Session

from app.models import Place

EARTH_RADIUS_KM = 6371


@dataclass
class Center:
    name: str
    district: str
    latitude: float
    longitude: float


class UnknownPlace(Exception):
    pass


class SeveralPlaces(Exception):
    def __init__(self, choices: list[Place]):
        self.choices = choices


def find_center(db: Session, search: str) -> Center:
    """Finds a postcode or city. "10827 Berlin" works too, the postcode decides.

    Many towns share a name. The one with most postcodes wins if it is clearly the
    biggest, so "Halle" is Halle (Saale). Otherwise the user has to choose.
    """
    postcode = re.match(r"[0-9]{5}\b", search)
    if postcode:
        matches = Place.postcode == postcode[0]
    else:
        name = func.lower(Place.name)
        wanted = func.lower(search)
        matches = or_(
            name == wanted,
            func.starts_with(name, wanted.concat(" ")),
        )
    places = db.scalars(select(Place).where(matches).order_by(Place.postcode)).all()
    if not places:
        raise UnknownPlace

    if not postcode:
        districts: dict[str, list[Place]] = {}
        for place in places:
            districts.setdefault(place.district, []).append(place)
        biggest = max(districts.values(), key=len)
        if len(biggest) < 0.75 * len(places):
            raise SeveralPlaces([found[0] for found in districts.values()])
        places = biggest

    return Center(
        name=min((place.name for place in places), key=len),
        district=places[0].district,
        latitude=median(place.latitude for place in places),
        longitude=median(place.longitude for place in places),
    )


def postcode_centers() -> Subquery:
    return (
        select(
            Place.postcode,
            func.avg(Place.latitude).label("latitude"),
            func.avg(Place.longitude).label("longitude"),
        )
        .group_by(Place.postcode)
        .subquery()
    )


def distance_km(center: Center, points: Subquery) -> ColumnElement[float]:
    """Straight-line distance, using the haversine formula."""
    latitude = func.radians(points.c.latitude)
    half_lat = (latitude - func.radians(center.latitude)) / 2
    half_lon = func.radians(points.c.longitude - center.longitude) / 2
    a = func.power(func.sin(half_lat), 2) + func.cos(latitude) * func.cos(
        func.radians(center.latitude)
    ) * func.power(func.sin(half_lon), 2)
    return 2 * EARTH_RADIUS_KM * func.asin(func.sqrt(a))
