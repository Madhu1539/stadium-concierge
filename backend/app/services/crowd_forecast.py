"""
Crowd forecast service — wraps the ML predict module with DB integration and caching.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import CrowdReading, Zone
from app.ml.predict import predict as ml_predict
from app.schemas.crowd import (
    DensityReading,
    DensityResponse,
    ForecastPoint,
    ZoneForecast,
    ForecastResponse,
)

logger = logging.getLogger(__name__)

# Simple in-memory cache: {zone_id: (timestamp, forecast)}
_forecast_cache: dict[str, tuple[datetime, list[dict]]] = {}
CACHE_TTL_SECONDS = 60


class CrowdForecastService:
    """Provides current density readings and density forecasts."""

    async def get_current_density(self, db: AsyncSession) -> DensityResponse:
        """Get the latest density reading for every zone."""
        # Subquery: max timestamp per zone
        latest_ts = (
            select(
                CrowdReading.zone_id,
                func.max(CrowdReading.timestamp).label("max_ts"),
            )
            .group_by(CrowdReading.zone_id)
            .subquery()
        )

        stmt = (
            select(CrowdReading, Zone)
            .join(Zone, CrowdReading.zone_id == Zone.id)
            .join(
                latest_ts,
                (CrowdReading.zone_id == latest_ts.c.zone_id)
                & (CrowdReading.timestamp == latest_ts.c.max_ts),
            )
        )

        result = await db.execute(stmt)
        rows = result.all()

        readings = []
        for reading, zone in rows:
            readings.append(
                DensityReading(
                    zone_id=str(zone.id),
                    zone_name=zone.name,
                    zone_type=zone.zone_type.value,
                    density=reading.density,
                    headcount=reading.headcount,
                    capacity=zone.capacity,
                    timestamp=reading.timestamp,
                )
            )

        return DensityResponse(
            readings=readings,
            timestamp=datetime.now(timezone.utc),
        )

    async def get_zone_history(
        self, db: AsyncSession, zone_id: str, limit: int = 12
    ) -> list[DensityReading]:
        """Get the last N readings for a specific zone (for sparklines)."""
        stmt = (
            select(CrowdReading, Zone)
            .join(Zone, CrowdReading.zone_id == Zone.id)
            .where(Zone.id == zone_id)
            .order_by(CrowdReading.timestamp.desc())
            .limit(limit)
        )
        result = await db.execute(stmt)
        rows = list(reversed(result.all()))

        return [
            DensityReading(
                zone_id=str(zone.id),
                zone_name=zone.name,
                zone_type=zone.zone_type.value,
                density=reading.density,
                headcount=reading.headcount,
                capacity=zone.capacity,
                timestamp=reading.timestamp,
            )
            for reading, zone in rows
        ]

    async def get_forecast(
        self, db: AsyncSession, horizon_minutes: int = 30
    ) -> ForecastResponse:
        """Get density forecast for all zones."""
        zones = (await db.execute(select(Zone))).scalars().all()
        forecasts = []

        for zone in zones:
            zone_id_str = str(zone.id)
            forecast_data = self._get_cached_forecast(zone_id_str, horizon_minutes)

            if forecast_data is None:
                # Get last known timestamp for this zone
                last_reading = await db.execute(
                    select(CrowdReading.timestamp)
                    .where(CrowdReading.zone_id == zone.id)
                    .order_by(CrowdReading.timestamp.desc())
                    .limit(1)
                )
                last_ts_row = last_reading.scalar_one_or_none()
                last_ts = last_ts_row if last_ts_row else datetime.now(timezone.utc)

                # Get recent readings for moving-average fallback (Bug 9)
                recent_stmt = (
                    select(CrowdReading.density)
                    .where(CrowdReading.zone_id == zone.id)
                    .order_by(CrowdReading.timestamp.desc())
                    .limit(3)
                )
                recent_res = await db.execute(recent_stmt)
                recent_densities = list(recent_res.scalars().all())

                forecast_data = ml_predict(zone_id_str, horizon_minutes, last_ts, recent_densities)
                self._cache_forecast(zone_id_str, forecast_data, horizon_minutes)

            points = [
                ForecastPoint(
                    timestamp=p["timestamp"],
                    predicted_density=p["predicted_density"],
                    lower_bound=p["lower_bound"],
                    upper_bound=p["upper_bound"],
                )
                for p in forecast_data
            ]

            forecasts.append(
                ZoneForecast(
                    zone_id=zone_id_str,
                    zone_name=zone.name,
                    points=points,
                )
            )

        return ForecastResponse(forecasts=forecasts, horizon_minutes=horizon_minutes)

    def _get_cached_forecast(
        self, zone_id: str, horizon: int
    ) -> list[dict] | None:
        cache_key = f"{zone_id}:{horizon}"
        if cache_key in _forecast_cache:
            ts, data = _forecast_cache[cache_key]
            age = (datetime.now(timezone.utc) - ts).total_seconds()
            if age < CACHE_TTL_SECONDS:
                return data
            else:
                del _forecast_cache[cache_key] # Evict expired immediately
        return None

    def _cache_forecast(self, zone_id: str, data: list[dict], horizon: int = 30) -> None:
        # Prevent unbound memory growth by pruning expired entries and enforcing capacity limit (Bug 13)
        now = datetime.now(timezone.utc)
        expired_keys = [
            k for k, (ts, _) in _forecast_cache.items()
            if (now - ts).total_seconds() >= CACHE_TTL_SECONDS
        ]
        for k in expired_keys:
            del _forecast_cache[k]

        # Enforce hard limit of 500 cached queries
        if len(_forecast_cache) >= 500:
            # Remove oldest 50%
            sorted_keys = sorted(_forecast_cache.keys(), key=lambda k: _forecast_cache[k][0])
            for k in sorted_keys[:250]:
                del _forecast_cache[k]

        cache_key = f"{zone_id}:{horizon}"
        _forecast_cache[cache_key] = (now, data)


# Module-level singleton
crowd_forecast_service = CrowdForecastService()
