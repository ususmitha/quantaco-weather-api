from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine
from models import Venue

SAMPLE_VENUES = (
    (1, "Shimla", 31.1048, 77.1734),
    (2, "Mumbai", 19.0760, 72.8777),
    (3, "Hyderabad", 17.3850, 78.4867),
)


def seed_venues(db: Session) -> None:
    for venue_id, name, latitude, longitude in SAMPLE_VENUES:
        venue = db.get(Venue, venue_id)
        if venue is None:
            db.add(Venue(id=venue_id, name=name, latitude=latitude, longitude=longitude))
            continue
        venue.name = name
        venue.latitude = latitude
        venue.longitude = longitude


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        seed_venues(db)
    print("Database initialized; sample venues synchronized.")


if __name__ == "__main__":
    main()
