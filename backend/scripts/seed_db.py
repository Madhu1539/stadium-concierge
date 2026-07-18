"""
Seed the database with demo venue and zones.

Usage: python -m scripts.seed_db
"""

import asyncio
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.config import settings
from app.db.models import Base, Venue, Zone, ZoneType

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DEMO_ZONES = [
    # Gates
    {"name": "Gate A (North)", "zone_type": ZoneType.GATE, "capacity": 2000},
    {"name": "Gate B (East)", "zone_type": ZoneType.GATE, "capacity": 2000},
    {"name": "Gate C (South)", "zone_type": ZoneType.GATE, "capacity": 2000},
    {"name": "Gate D (West)", "zone_type": ZoneType.GATE, "capacity": 1500},
    # Sections
    {"name": "North Stand (101-110)", "zone_type": ZoneType.SECTION, "capacity": 20000},
    {"name": "East Stand (111-120)", "zone_type": ZoneType.SECTION, "capacity": 20000},
    {"name": "South Stand (121-130)", "zone_type": ZoneType.SECTION, "capacity": 20000},
    {"name": "West Stand (131-140)", "zone_type": ZoneType.SECTION, "capacity": 22000},
    # Concourses
    {"name": "Lower Concourse", "zone_type": ZoneType.CONCOURSE, "capacity": 8000},
    {"name": "Upper Concourse", "zone_type": ZoneType.CONCOURSE, "capacity": 6000},
    # Concessions
    {"name": "Food Court Level 1", "zone_type": ZoneType.CONCESSION, "capacity": 3000},
    {"name": "Food Court Level 2", "zone_type": ZoneType.CONCESSION, "capacity": 2000},
]


async def seed():
    from app.db.session import engine, async_session_factory, switch_to_sqlite

    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception as e:
        logger.error(f"❌ PostgreSQL connection failed: {e}. Falling back to SQLite.")
        await switch_to_sqlite()
        
        # Use the updated engine
        from app.db.session import engine as fallback_engine
        async with fallback_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    # Re-import factories to get the active one
    from app.db.session import engine as active_engine, async_session_factory as active_session_factory

    async with active_session_factory() as db:
        # Check if venue already exists
        existing = await db.execute(select(Venue).limit(1))
        if existing.scalar_one_or_none():
            logger.info("Database already seeded — skipping.")
            await active_engine.dispose()
            return


        # Create venue
        venue = Venue(
            name="MetLife Stadium",
            city="East Rutherford, NJ",
            capacity=82500,
            metadata_json={
                "country": "USA",
                "tournament": "FIFA World Cup 2026",
                "surface": "Artificial turf",
                "opened": 2010,
            },
        )
        db.add(venue)
        await db.flush()

        # Create zones
        for zone_data in DEMO_ZONES:
            zone = Zone(venue_id=venue.id, **zone_data)
            db.add(zone)

        await db.commit()
        logger.info(f"✅ Seeded venue '{venue.name}' with {len(DEMO_ZONES)} zones")

    await active_engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
