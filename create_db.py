from database import Base, SessionLocal, engine
from models import Venue

SAMPLE_VENUES = (
    (1, "Shimla", 31.1048, 77.1734),
    (2, "Mumbai", 19.0760, 72.8777),
    (3, "Hyderabad", 17.3850, 78.4867),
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
