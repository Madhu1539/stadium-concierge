"""
Crowd API router — density heatmap, forecasts, advisories, and simulation.
"""

import logging
import os
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import CrowdReading, Zone, ReadingSource
from app.db.session import get_db
from app.schemas.crowd import (
    AdvisoryResponse,
    DensityReading,
    DensityResponse,
    ForecastResponse,
    SimulateTickResponse,
)
from app.services.crowd_advisory import crowd_advisory_service
from app.services.crowd_forecast import crowd_forecast_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/crowd", tags=["crowd"])

# Simulation state
_sim_tick = 0

# Admin key protection for simulation/advisory endpoints
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "stadium-admin-2026")

async def verify_admin_key(x_admin_key: str = Header(default=None)):
    """Dependency that validates the admin API key for protected endpoints."""
    if x_admin_key != ADMIN_API_KEY:
        raise HTTPException(
            status_code=403,
            detail="Forbidden: Invalid or missing X-Admin-Key header.",
        )


@router.get("/density", response_model=DensityResponse)
async def get_current_density(db: AsyncSession = Depends(get_db)):
    """Get the latest density reading for every zone (for heatmap)."""
    return await crowd_forecast_service.get_current_density(db)


@router.get("/density/{zone_id}/history")
async def get_zone_history(
    zone_id: str,
    limit: int = Query(default=12, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Get the last N density readings for a zone (for sparkline)."""
    readings = await crowd_forecast_service.get_zone_history(db, zone_id, limit)
    return {"zone_id": zone_id, "readings": readings}


@router.get("/forecast", response_model=ForecastResponse)
async def get_forecast(
    horizon: int = Query(default=30, ge=5, le=120, description="Forecast horizon in minutes"),
    db: AsyncSession = Depends(get_db),
):
    """Get density forecast for all zones."""
    return await crowd_forecast_service.get_forecast(db, horizon)


@router.get("/advisories", response_model=AdvisoryResponse)
async def get_advisories(db: AsyncSession = Depends(get_db)):
    """Get all currently active advisories."""
    return await crowd_advisory_service.get_active_advisories(db)


@router.post("/advisories/generate", response_model=AdvisoryResponse)
async def generate_advisories(
    db: AsyncSession = Depends(get_db),
    _admin: None = Depends(verify_admin_key),
):
    """Manually trigger advisory generation (evaluates thresholds + generates briefings)."""
    return await crowd_advisory_service.generate_advisories(db)


@router.post("/simulate/tick", response_model=SimulateTickResponse)
async def simulate_tick(
    db: AsyncSession = Depends(get_db),
    _admin: None = Depends(verify_admin_key),
):
    """
    Advance the crowd simulation by one 5-minute time step.

    Picks the next set of readings from the pre-loaded data and inserts them.
    Used for live demo purposes.
    """
    global _sim_tick
    import math
    import random

    zones = (await db.execute(select(Zone))).scalars().all()
    now = datetime.now(timezone.utc)

    for zone in zones:
        # Generate a realistic density curve based on tick
        # Simulates match-day pattern: ramp up → peak → halftime dip → second peak → exit
        t = _sim_tick * 5  # minutes
        base = _match_day_curve(t, zone.zone_type.value)
        noise = random.uniform(-0.05, 0.05)
        density = max(0.0, min(1.0, base + noise))
        headcount = int(density * zone.capacity)

        reading = CrowdReading(
            zone_id=zone.id,
            timestamp=now,
            density=round(density, 3),
            headcount=headcount,
            source=ReadingSource.SIMULATED,
        )
        db.add(reading)

    await db.flush()
    _sim_tick += 1

    return SimulateTickResponse(
        tick=_sim_tick,
        timestamp=now,
        message=f"Simulated tick {_sim_tick} (t={_sim_tick * 5}min). {len(zones)} zones updated.",
    )


def _match_day_curve(minutes: int, zone_type: str) -> float:
    """
    Generate a realistic match-day density value for a given minute offset.

    Pattern: gates open at t=0, kickoff at t=60, halftime ~t=105-120, full-time ~t=150.
    """
    import math

    # Arrival curve (logistic, saturates by kickoff)
    arrival = 1.0 / (1.0 + math.exp(-0.08 * (minutes - 40)))

    # Halftime dip (Gaussian dip centered at t=110)
    halftime_dip = 0.15 * math.exp(-((minutes - 110) ** 2) / 200)

    # Departure curve (sigmoid drop starting at t=150)
    departure = 1.0 / (1.0 + math.exp(-0.1 * (minutes - 160)))

    base = arrival - halftime_dip - departure * 0.7

    # Zone-type adjustments
    if zone_type == "gate":
        # Gates spike during entry and exit
        entry_spike = 0.2 * math.exp(-((minutes - 30) ** 2) / 300)
        exit_spike = 0.2 * math.exp(-((minutes - 155) ** 2) / 200)
        base = base + entry_spike + exit_spike
    elif zone_type == "concourse":
        # Concourses spike at halftime
        halftime_spike = 0.25 * math.exp(-((minutes - 108) ** 2) / 150)
        base = base + halftime_spike
    elif zone_type == "concession":
        # Concessions peak just before kickoff and at halftime
        pre_game = 0.15 * math.exp(-((minutes - 50) ** 2) / 200)
        halftime_rush = 0.3 * math.exp(-((minutes - 108) ** 2) / 150)
        base = base + pre_game + halftime_rush

    return max(0.0, min(1.0, base))
