"""Performance forecasting using historical metrics."""

import uuid
from datetime import date, timedelta

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ad_account import AdAccount
from app.models.metric import Metric
from app.schemas.ai import ForecastPoint, PerformanceForecastResponse


async def predict_performance(
    workspace_id: uuid.UUID,
    campaign_id: uuid.UUID | None,
    forecast_days: int,
    db: AsyncSession,
) -> PerformanceForecastResponse:
    """Predict future performance based on historical trends.

    Uses a simple linear regression on daily metrics as a baseline.
    In production, this would use XGBoost with features like day-of-week,
    seasonality, spend levels, and competitive signals.
    """
    # Get historical metrics (last 60 days)
    end_date = date.today()
    start_date = end_date - timedelta(days=60)

    accounts_q = select(AdAccount.id).where(
        AdAccount.workspace_id == workspace_id,
        AdAccount.is_active.is_(True),
    )

    query = select(Metric).where(
        Metric.ad_account_id.in_(accounts_q),
        Metric.time >= start_date,
        Metric.time <= end_date,
    ).order_by(Metric.time)

    result = await db.execute(query)
    metrics = result.scalars().all()

    if not metrics:
        return PerformanceForecastResponse(forecast=[], model_accuracy=None)

    # Aggregate daily totals
    daily: dict[date, dict] = {}
    for m in metrics:
        d = m.time.date() if hasattr(m.time, "date") else m.time
        if d not in daily:
            daily[d] = {"spend": 0.0, "conversions": 0, "revenue": 0.0}
        daily[d]["spend"] += float(m.spend or 0)
        daily[d]["conversions"] += int(m.conversions or 0)
        daily[d]["revenue"] += float(m.revenue or 0)

    sorted_dates = sorted(daily.keys())
    if len(sorted_dates) < 7:
        return PerformanceForecastResponse(forecast=[], model_accuracy=None)

    # Simple linear trend + day-of-week seasonality
    n = len(sorted_dates)
    x = np.arange(n, dtype=float)

    spend_values = np.array([daily[d]["spend"] for d in sorted_dates])
    conv_values = np.array([daily[d]["conversions"] for d in sorted_dates], dtype=float)
    rev_values = np.array([daily[d]["revenue"] for d in sorted_dates])

    def fit_and_predict(values, forecast_days, start_idx):
        """Fit linear regression and predict future values."""
        if np.std(values) == 0:
            return np.full(forecast_days, np.mean(values)), 0.0

        # Linear fit
        coeffs = np.polyfit(x, values, 1)
        trend = np.polyval(coeffs, np.arange(start_idx, start_idx + forecast_days))

        # Day-of-week adjustment
        dow_avg = np.zeros(7)
        dow_count = np.zeros(7)
        for i, d in enumerate(sorted_dates):
            dow = d.weekday()
            residual = values[i] - np.polyval(coeffs, i)
            dow_avg[dow] += residual
            dow_count[dow] += 1
        dow_adjustment = np.where(dow_count > 0, dow_avg / dow_count, 0)

        predictions = []
        for i in range(forecast_days):
            future_date = sorted_dates[-1] + timedelta(days=i + 1)
            adj = dow_adjustment[future_date.weekday()]
            pred = max(0, trend[i] + adj)
            predictions.append(pred)

        # R-squared for accuracy
        y_pred = np.polyval(coeffs, x)
        ss_res = np.sum((values - y_pred) ** 2)
        ss_tot = np.sum((values - np.mean(values)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        return np.array(predictions), max(0, r_squared)

    spend_pred, spend_r2 = fit_and_predict(spend_values, forecast_days, n)
    conv_pred, conv_r2 = fit_and_predict(conv_values, forecast_days, n)
    rev_pred, rev_r2 = fit_and_predict(rev_values, forecast_days, n)

    # Average accuracy
    model_accuracy = (spend_r2 + conv_r2 + rev_r2) / 3

    # Build forecast with confidence intervals (±20% as simple estimate)
    forecast = []
    for i in range(forecast_days):
        future_date = sorted_dates[-1] + timedelta(days=i + 1)
        forecast.append(
            ForecastPoint(
                date=future_date.isoformat(),
                predicted_spend=round(float(spend_pred[i]), 2),
                predicted_conversions=round(float(conv_pred[i]), 2),
                predicted_revenue=round(float(rev_pred[i]), 2),
                confidence_low=round(float(rev_pred[i] * 0.8), 2),
                confidence_high=round(float(rev_pred[i] * 1.2), 2),
            )
        )

    return PerformanceForecastResponse(
        forecast=forecast,
        model_accuracy=round(model_accuracy, 4),
    )
