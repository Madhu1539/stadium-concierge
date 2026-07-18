"""
Training script for crowd density forecasting models.

Usage: python -m app.ml.train
"""

import asyncio
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

from app.config import settings
from app.db.models import CrowdReading, Zone
from app.ml.predict import train_zone_model, HAS_PROPHET

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def train_all_models():
    """Train a Prophet model for every zone that has crowd readings."""
    if not HAS_PROPHET:
        logger.warning("Prophet is not installed. Skipping model training. Forecasts will use the moving average fallback.")
        return

    engine = create_async_engine(settings.database_url)

    session_factory = async_sessionmaker(engine)

    async with session_factory() as db:
        # Get all zones
        zones = (await db.execute(select(Zone))).scalars().all()
        logger.info(f"Found {len(zones)} zones")

        for zone in zones:
            # Fetch readings for this zone
            result = await db.execute(
                select(CrowdReading)
                .where(CrowdReading.zone_id == zone.id)
                .order_by(CrowdReading.timestamp)
            )
            readings = result.scalars().all()

            if len(readings) < 10:
                logger.warning(
                    f"Zone '{zone.name}' has only {len(readings)} readings, skipping"
                )
                continue

            readings_data = [
                {"timestamp": r.timestamp, "density": r.density} for r in readings
            ]

            train_zone_model(str(zone.id), readings_data)
            logger.info(f"✓ Trained model for zone '{zone.name}' ({len(readings)} readings)")

    await engine.dispose()
    logger.info("Training complete for all zones.")


if __name__ == "__main__":
    asyncio.run(train_all_models())
