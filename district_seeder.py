from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models.district_model import District

MALAWI_DISTRICTS = [
    "Chitipa",
    "Karonga",
    "Rumphi",
    "Mzimba",
    "Nkhata Bay",
    "Likoma",
    "Kasungu",
    "Nkhotakota",
    "Dedza",
    "Dowa",
    "Mchinji",
    "Ntchisi",
    "Balaka",
    "Blantyre",
    "Chikwawa",
    "Machinga",
    "Mangochi",
    "Mulanje",
    "Mwanza",
    "Neno",
    "Nsanje",
    "Phalombe",
    "Thyolo",
    "Zomba",
]

def seed_districts(db: Session):
    for name in MALAWI_DISTRICTS:
        # Check if district already exists
        exists = db.scalar(select(District).where(District.name == name))
        if not exists:
            district = District(name=name)
            db.add(district)
            print(f"Added district: {name}")
        else:
            print(f"District already exists: {name}")
    db.commit()
    print("Seeding complete.")

if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed_districts(db)
    finally:
        db.close()
