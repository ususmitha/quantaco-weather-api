from database import Base, SessionLocal, engine
from models import Venue

SAMPLE_VENUES = (
    (1, "Venue1", 52.52, 13.41),
    (2, "Venue2", -30.0, 153.125),
    (3, "Venue3", 44.4375, 26.125),
)


def main() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal.begin() as db:
        for venue_id, name, latitude, longitude in SAMPLE_VENUES:
            if db.get(Venue, venue_id) is None:
                db.add(Venue(id=venue_id, name=name, latitude=latitude, longitude=longitude))
    print("Database initialized; missing sample venues seeded.")


if __name__ == "__main__":
    main()
