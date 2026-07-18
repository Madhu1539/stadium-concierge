"""
Pydantic request/response models for the Crowd API.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class DensityReading(BaseModel):
    """Current density reading for a single zone."""
    zone_id: str
    zone_name: str
    zone_type: str
    density: float = Field(..., ge=0.0, le=1.0, description="0.0=empty, 1.0=full capacity")
    headcount: int = 0
    capacity: int = 0
    timestamp: datetime


class DensityResponse(BaseModel):
    """All current zone density readings (for heatmap)."""
    readings: list[DensityReading]
    timestamp: datetime


class ForecastPoint(BaseModel):
    """A single point in a density forecast."""
    timestamp: datetime
    predicted_density: float
    lower_bound: float
    upper_bound: float


class ZoneForecast(BaseModel):
    """Forecast for a single zone."""
    zone_id: str
    zone_name: str
    points: list[ForecastPoint]


class ForecastResponse(BaseModel):
    """Forecast data for all (or selected) zones."""
    forecasts: list[ZoneForecast]
    horizon_minutes: int


class Advisory(BaseModel):
    """A crowd advisory / alert."""
    id: str
    zone_id: str
    zone_name: str
    severity: Literal["green", "yellow", "red"]
    headline: str
    body_text: str = ""
    staff_briefing: str = ""
    created_at: datetime
    expires_at: datetime | None = None


class AdvisoryResponse(BaseModel):
    """Active advisories list."""
    advisories: list[Advisory]
    total: int


class ZoneHistoryRequest(BaseModel):
    """Query params for zone history."""
    limit: int = Field(default=12, le=100)


class SimulateTickResponse(BaseModel):
    """Response after advancing the simulation."""
    tick: int
    timestamp: datetime
    message: str = "Simulation advanced by one time step."
