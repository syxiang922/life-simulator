import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'server'))

import json
import re
from database import engine, SessionLocal, Base
from models.event import Event
from data.event_data import ALL_EVENTS

Base.metadata.create_all(bind=engine)


def parse_age_range(tags, requires):
    age_min, age_max = 0, 100
    for tag in (tags or []) + (requires or []):
        m = re.match(r"age:(\d+)-(\d+)", tag)
        if m:
            age_min = max(age_min, int(m.group(1)))
            age_max = min(age_max, int(m.group(2)))
    return age_min, age_max


def parse_category(tags):
    for tag in (tags or []):
        if tag.startswith("category:"):
            return tag.split(":", 1)[1]
    return "general"


def migrate():
    db = SessionLocal()
    try:
        existing = db.query(Event).count()
        if existing > 0:
            print(f"Events table already has {existing} rows, skipping migration")
            return

        count = 0
        for world, events in ALL_EVENTS.items():
            for evt in events:
                age_min, age_max = parse_age_range(evt.get("tags", []), evt.get("requires", []))
                category = parse_category(evt.get("tags", []))

                choices_clean = []
                for c in evt.get("choices", []):
                    choices_clean.append({"id": c["id"], "text": c["text"]})

                row = Event(
                    world=world,
                    age_min=age_min,
                    age_max=age_max,
                    category=category,
                    mainline=evt.get("mainline"),
                    title=evt.get("title", ""),
                    description=evt.get("content", ""),
                    choices=choices_clean,
                    attr_changes=evt.get("attr_changes"),
                    money_changes=evt.get("money_changes"),
                    tags=evt.get("tags", []),
                    rarity=evt.get("rarity", "common"),
                    requires=evt.get("requires", []),
                    excludes=evt.get("excludes", []),
                    state_changes=evt.get("state_changes"),
                    is_active=1,
                )
                db.add(row)
                count += 1

        db.commit()
        print(f"Migrated {count} events to MySQL")
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
