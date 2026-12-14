from database import Base, engine, SessionLocal
from models import Venue

# Create database tables
Base.metadata.create_all(bind=engine)

# Create database session
db = SessionLocal()

# Sample venues from the assessment
venues = [
    {
        "id": 1,
        "name": "India",
        "latitude": 52.52,
        "longitude": 13.41
    },
    {
        "id": 2,
        "name": "UK",
        "latitude": -30.0,
        "longitude": 153.125
    },
    {
        "id": 3,
        "name": "USA",
        "latitude": 44.4375,
        "longitude": 26.125
    }
]

try:
    for venue_data in venues:
        existing_venue = db.query(Venue).filter(
            Venue.id == venue_data["id"]
        ).first()

        if existing_venue:
            existing_venue.name = venue_data["name"]
            existing_venue.latitude = venue_data["latitude"]
            existing_venue.longitude = venue_data["longitude"]
        else:
            db.add(Venue(**venue_data))

    db.commit()

    print("Database created successfully!")
    print("Venue and Weather tables are ready.")

    print("\nRegistered venues:")

    for venue in db.query(Venue).order_by(Venue.id).all():
        print(
            venue.id,
            venue.name,
            venue.latitude,
            venue.longitude
        )

except Exception as error:
    db.rollback()
    print("Database initialization failed:", error)

finally:
    db.close()