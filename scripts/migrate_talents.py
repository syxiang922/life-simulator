import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))

from database import engine, SessionLocal, Base
from models.event import Talent
from data.talent_data import ALL_TALENTS

Base.metadata.create_all(bind=engine)


def get_age_group(age):
    if age <= 6:
        return "0-6"
    elif age <= 10:
        return "6-10"
    elif age <= 18:
        return "10-18"
    elif age <= 30:
        return "18-30"
    elif age <= 50:
        return "30-50"
    else:
        return "50+"


def migrate():
    db = SessionLocal()
    try:
        existing = db.query(Talent).count()
        if existing > 0:
            print(f"Talents table already has {existing} rows, skipping migration")
            return

        count = 0
        for world, age_groups in ALL_TALENTS.items():
            for age_group, polarity_groups in age_groups.items():
                for polarity, talents in polarity_groups.items():
                    for t in talents:
                        row = Talent(
                            talent_id=t.get("id", f"tal_{world}_{count}"),
                            world=world,
                            age_group=age_group,
                            polarity=polarity,
                            name=t.get("name", ""),
                            grade=t.get("grade", "C"),
                            description=t.get("desc", ""),
                            effect=t.get("effect", {}),
                            rarity=t.get("rarity", 0.1),
                            decay_config=t.get("decay_config"),
                            slot_weight=t.get("slot_weight", 1.0),
                            is_premium=t.get("is_premium", False),
                            is_active=1,
                        )
                        db.add(row)
                        count += 1

        db.commit()
        print(f"Migrated {count} talents to MySQL")
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
