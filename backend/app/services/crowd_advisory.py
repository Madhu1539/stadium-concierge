"""
Crowd advisory generation — evaluates density thresholds and generates
plain-English staff briefings via Gemini.
"""

import logging
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm_client import llm_client
from app.db.models import Alert, Severity, Zone
from app.schemas.crowd import Advisory, AdvisoryResponse, DensityReading
from app.services.crowd_forecast import crowd_forecast_service

logger = logging.getLogger(__name__)

_ADVISORY_PROMPT_TEMPLATE = (
    Path(__file__).parent.parent / "ai" / "prompts" / "advisory_system.txt"
).read_text(encoding="utf-8")

VENUE_NAME = "MetLife Stadium"

# Severity thresholds
YELLOW_DENSITY = 0.60
RED_DENSITY = 0.80
YELLOW_FORECAST = 0.70
RED_FORECAST = 0.85


class CrowdAdvisoryService:
    """Generates and manages crowd density advisories."""

    async def generate_advisories(
        self, db: AsyncSession
    ) -> AdvisoryResponse:
        """
        Evaluate current density + forecast for all zones,
        generate advisories for YELLOW/RED zones, and persist them.
        """
        # 1. Get current readings and forecast
        density_resp = await crowd_forecast_service.get_current_density(db)
        forecast_resp = await crowd_forecast_service.get_forecast(db, horizon_minutes=30)

        # 2. Build a lookup of max forecasted density per zone
        forecast_max: dict[str, float] = {}
        for zf in forecast_resp.forecasts:
            if zf.points:
                forecast_max[zf.zone_id] = max(p.predicted_density for p in zf.points)

        # 3. Evaluate severity per zone
        zones_needing_advisory: list[tuple[DensityReading, str, float]] = []

        for reading in density_resp.readings:
            max_forecast = forecast_max.get(reading.zone_id, reading.density)
            severity = self._evaluate_severity(reading.density, max_forecast)

            if severity in (Severity.YELLOW, Severity.RED):
                zones_needing_advisory.append(
                    (reading, severity.value, max_forecast)
                )

        # 4. If there are zones needing advisories, generate a staff briefing
        advisories = []

        if zones_needing_advisory:
            try:
                # Expire old alerts
                await db.execute(
                    update(Alert).where(Alert.is_active == True).values(is_active=False)
                )

                # Format data for LLM prompt
                density_data = "\n".join(
                    f"- {r.zone_name} ({r.zone_type}): current={r.density:.1%}, "
                    f"headcount={r.headcount}/{r.capacity}, forecast_max={fm:.1%}"
                    for r, sev, fm in zones_needing_advisory
                )
                forecast_data = "\n".join(
                    f"- {r.zone_name}: predicted peak {fm:.1%} within next 30 minutes"
                    for r, sev, fm in zones_needing_advisory
                )

                # Determine overall severity
                overall_severity = (
                    "RED"
                    if any(s == "red" for _, s, _ in zones_needing_advisory)
                    else "YELLOW"
                )

                # Generate staff briefing via LLM with safe fallback
                system_prompt = _ADVISORY_PROMPT_TEMPLATE.format(
                    venue_name=VENUE_NAME,
                    horizon_minutes=30,
                    density_data=density_data,
                    forecast_data=forecast_data,
                )
                
                try:
                    briefing = await llm_client.generate(
                        system_prompt,
                        [{"role": "user", "content": "Generate the advisory briefing now."}],
                        max_tokens=512,
                    )
                except Exception as llm_err:
                    logger.warning(f"Gemini briefing generation failed ({llm_err}). Falling back to template-based briefing.")
                    # Operational rule-based briefing template
                    briefing = (
                        f"🚨 SYSTEM ALERT - CRITICAL CROWD DENSITY AT METLIFE STADIUM\n"
                        f"Operational Status: {overall_severity} ALERT\n"
                        f"Affected Zones:\n{density_data}\n\n"
                        f"Required actions:\n"
                        f"1. Deploy extra stewards to guide ingress/egress flows.\n"
                        f"2. Adjust concession queue paths to maintain safety margins.\n"
                        f"3. Inform control center of crowd flow rates."
                    )

                # Create alert records
                for reading, severity_str, max_forecast in zones_needing_advisory:
                    severity_enum = Severity(severity_str)
                    headline = (
                        f"{'⚠️ HIGH' if severity_str == 'red' else '⚡ ELEVATED'} "
                        f"crowd density at {reading.zone_name}"
                    )

                    alert = Alert(
                        zone_id=uuid.UUID(reading.zone_id),
                        severity=severity_enum,
                        headline=headline,
                        body_text=(
                            f"Current density: {reading.density:.0%}. "
                            f"Forecast peak: {max_forecast:.0%} in next 30 min."
                        ),
                        staff_briefing=briefing,
                        is_active=True,
                        expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
                    )
                    db.add(alert)
                    await db.flush()

                    advisories.append(
                        Advisory(
                            id=str(alert.id),
                            zone_id=reading.zone_id,
                            zone_name=reading.zone_name,
                            severity=severity_str,
                            headline=headline,
                            body_text=alert.body_text,
                            staff_briefing=briefing,
                            created_at=alert.created_at or datetime.now(timezone.utc),
                            expires_at=alert.expires_at,
                        )
                    )
            except Exception as transaction_err:
                logger.error(f"Advisory generation failed: {transaction_err}. Rolling back transaction.")
                await db.rollback()
                raise transaction_err

        return AdvisoryResponse(advisories=advisories, total=len(advisories))

    async def get_active_advisories(
        self, db: AsyncSession
    ) -> AdvisoryResponse:
        """Return all currently active advisories from the database."""
        stmt = (
            select(Alert, Zone)
            .join(Zone, Alert.zone_id == Zone.id)
            .where(Alert.is_active == True)
            .order_by(Alert.created_at.desc())
        )
        result = await db.execute(stmt)
        rows = result.all()

        advisories = [
            Advisory(
                id=str(alert.id),
                zone_id=str(zone.id),
                zone_name=zone.name,
                severity=alert.severity.value,
                headline=alert.headline,
                body_text=alert.body_text,
                staff_briefing=alert.staff_briefing,
                created_at=alert.created_at,
                expires_at=alert.expires_at,
            )
            for alert, zone in rows
        ]

        return AdvisoryResponse(advisories=advisories, total=len(advisories))

    @staticmethod
    def _evaluate_severity(
        current_density: float, max_forecast: float
    ) -> Severity:
        """Determine severity based on current density and forecasted peak."""
        if current_density > RED_DENSITY or max_forecast > RED_FORECAST:
            return Severity.RED
        elif current_density > YELLOW_DENSITY or max_forecast > YELLOW_FORECAST:
            return Severity.YELLOW
        return Severity.GREEN


# Module-level singleton
crowd_advisory_service = CrowdAdvisoryService()
