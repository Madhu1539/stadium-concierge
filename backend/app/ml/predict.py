"""
Crowd density forecasting — Prophet-based time-series prediction per zone.

Security: Uses JSON serialization instead of pickle to prevent RCE attacks.
Fallback: Uses historical moving-average instead of a flat 0.5 constant.
"""

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

MODEL_STORE = Path(__file__).parent / "model_store"
MODEL_STORE.mkdir(parents=True, exist_ok=True)


HAS_PROPHET = False
try:
    from prophet import Prophet
    from prophet.serialize import model_to_json, model_from_json
    HAS_PROPHET = True
except ImportError:
    logger.info("Prophet forecasting library not installed. Falling back to moving average.")


def train_zone_model(zone_id: str, readings: list[dict]) -> Path:
    """
    Train a Prophet model for a specific zone using historical readings.

    Args:
        zone_id: UUID string of the zone.
        readings: List of dicts with 'timestamp' and 'density' keys.

    Returns:
        Path to the saved model file.
    """
    model_path = MODEL_STORE / f"{zone_id}.json"
    if not HAS_PROPHET:
        logger.warning("Prophet not available, skipping training.")
        return model_path

    df = pd.DataFrame(readings)
    df = df.rename(columns={"timestamp": "ds", "density": "y"})
    df["ds"] = pd.to_datetime(df["ds"])

    model = Prophet(
        changepoint_prior_scale=0.05,
        seasonality_prior_scale=10,
        daily_seasonality=True,
        weekly_seasonality=False,
        yearly_seasonality=False,
    )
    # Add match-day specific seasonality (3-hour cycle for a typical match)
    model.add_seasonality(name="match_cycle", period=0.125, fourier_order=5)

    model.fit(df)

    # Secure serialization using JSON instead of pickle (prevents RCE)
    with open(model_path, "w", encoding="utf-8") as f:
        f.write(model_to_json(model))

    logger.info(f"Trained Prophet model for zone {zone_id}, saved to {model_path}")
    return model_path


def predict(
    zone_id: str,
    horizon_minutes: int = 30,
    last_known_time: datetime | None = None,
    recent_densities: list[float] | None = None,
) -> list[dict]:
    """
    Generate density forecast for a zone.

    Returns list of dicts: {timestamp, predicted_density, lower_bound, upper_bound}
    Falls back to a moving-average forecast if no trained model exists or Prophet is missing.
    """
    model_path = MODEL_STORE / f"{zone_id}.json"

    if not HAS_PROPHET or not model_path.exists():
        if not HAS_PROPHET:
            logger.debug("Prophet not available, using fallback forecast.")
        else:
            logger.warning(f"No model for zone {zone_id}, returning moving-average forecast")
        return _fallback_forecast(horizon_minutes, last_known_time, recent_densities)

    try:
        # Secure deserialization using JSON (no pickle)
        with open(model_path, "r", encoding="utf-8") as f:
            model = model_from_json(f.read())
    except Exception as e:
        logger.error(f"Failed to load model for zone {zone_id}: {e}")
        return _fallback_forecast(horizon_minutes, last_known_time, recent_densities)


    base_time = last_known_time or datetime.now(timezone.utc)
    periods = max(1, horizon_minutes // 5)

    future = model.make_future_dataframe(periods=periods, freq="5min", include_history=False)
    # Shift future to start from base_time
    future["ds"] = pd.date_range(start=base_time, periods=periods, freq="5min")

    forecast = model.predict(future)

    results = []
    for _, row in forecast.iterrows():
        results.append({
            "timestamp": row["ds"].isoformat(),
            "predicted_density": max(0.0, min(1.0, float(row["yhat"]))),
            "lower_bound": max(0.0, float(row["yhat_lower"])),
            "upper_bound": min(1.0, float(row["yhat_upper"])),
        })

    return results


def _fallback_forecast(
    horizon_minutes: int,
    base_time: datetime | None,
    recent_densities: list[float] | None = None,
) -> list[dict]:
    """
    Moving-average fallback forecast when no trained model is available.

    Uses the average of the last 3 known density values instead of a
    hardcoded 0.5, producing a more realistic baseline prediction.
    """
    base = base_time or datetime.now(timezone.utc)
    periods = max(1, horizon_minutes // 5)

    # Calculate moving average from recent readings (Bug 9 fix)
    if recent_densities and len(recent_densities) > 0:
        avg = sum(recent_densities[-3:]) / min(len(recent_densities), 3)
        avg = max(0.0, min(1.0, avg))
    else:
        avg = 0.5  # True unknown — only used if zero history exists

    margin = 0.1

    return [
        {
            "timestamp": (base + timedelta(minutes=5 * i)).isoformat(),
            "predicted_density": round(avg, 3),
            "lower_bound": round(max(0.0, avg - margin), 3),
            "upper_bound": round(min(1.0, avg + margin), 3),
        }
        for i in range(1, periods + 1)
    ]
