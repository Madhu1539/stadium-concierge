import pytest
import uuid
from datetime import datetime, timezone
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import Venue, Zone, ZoneType, CrowdReading, ReadingSource, Alert, Severity

async def _seed_test_venue_and_zones(db: AsyncSession):
    """Seed a test venue and a few zones."""
    venue = Venue(
        id=uuid.uuid4(),
        name="Test Stadium",
        city="Test City",
        capacity=50000,
    )
    db.add(venue)
    await db.flush()

    zone1 = Zone(
        id=uuid.uuid4(),
        venue_id=venue.id,
        name="North Stand (101-110)",
        zone_type=ZoneType.SECTION,
        capacity=10000,
    )
    zone2 = Zone(
        id=uuid.uuid4(),
        venue_id=venue.id,
        name="Gate A (North)",
        zone_type=ZoneType.GATE,
        capacity=5000,
    )
    db.add_all([zone1, zone2])
    await db.flush()
    return venue, zone1, zone2

@pytest.mark.asyncio
async def test_simulate_tick_creates_readings(client: AsyncClient, db_session: AsyncSession):
    """Test that simulate/tick endpoint generates density values for all zones."""
    venue, zone1, zone2 = await _seed_test_venue_and_zones(db_session)
    await db_session.commit()

    # Call simulation tick
    response = await client.post("/api/crowd/simulate/tick", headers={"X-Admin-Key": "stadium-admin-2026"})
    assert response.status_code == 200
    data = response.json()
    assert data["tick"] == 1
    assert "updated" in data["message"]

    # Verify database has readings
    result = await db_session.execute(select(CrowdReading))
    readings = result.scalars().all()
    assert len(readings) == 2
    for r in readings:
        assert 0.0 <= r.density <= 1.0
        assert r.source == ReadingSource.SIMULATED

@pytest.mark.asyncio
async def test_get_density_endpoint(client: AsyncClient, db_session: AsyncSession):
    """Test getting current density maps."""
    venue, zone1, zone2 = await _seed_test_venue_and_zones(db_session)
    
    # Add a mock reading
    reading1 = CrowdReading(
        zone_id=zone1.id,
        timestamp=datetime.now(timezone.utc),
        density=0.45,
        headcount=4500,
        source=ReadingSource.SENSOR,
    )
    db_session.add(reading1)
    await db_session.commit()

    response = await client.get("/api/crowd/density")
    assert response.status_code == 200
    data = response.json()
    assert "readings" in data
    readings_list = data["readings"]
    assert len(readings_list) == 1
    assert readings_list[0]["zone_name"] == "North Stand (101-110)"
    assert readings_list[0]["density"] == 0.45
    assert readings_list[0]["headcount"] == 4500

@pytest.mark.asyncio
async def test_advisory_generation_rules(client: AsyncClient, db_session: AsyncSession):
    """Test that critical densities generate correct alerts and database records."""
    venue, zone1, zone2 = await _seed_test_venue_and_zones(db_session)
    
    # Zone 1 at critical density (0.90)
    reading1 = CrowdReading(
        zone_id=zone1.id,
        timestamp=datetime.now(timezone.utc),
        density=0.90,
        headcount=9000,
        source=ReadingSource.SENSOR,
    )
    # Zone 2 at normal density (0.20)
    reading2 = CrowdReading(
        zone_id=zone2.id,
        timestamp=datetime.now(timezone.utc),
        density=0.20,
        headcount=1000,
        source=ReadingSource.SENSOR,
    )
    db_session.add_all([reading1, reading2])
    await db_session.commit()

    # Generate advisories
    response = await client.post("/api/crowd/advisories/generate", headers={"X-Admin-Key": "stadium-admin-2026"})
    assert response.status_code == 200
    data = response.json()
    advisories = data["advisories"]
    
    # Should have triggered at least 1 alert for the high density zone
    assert len(advisories) >= 1
    red_alerts = [a for a in advisories if a["severity"] == "red"]
    assert len(red_alerts) >= 1
    assert red_alerts[0]["zone_name"] == "North Stand (101-110)"
