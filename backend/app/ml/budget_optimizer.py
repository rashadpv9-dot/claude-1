"""Cross-channel budget optimization using constrained optimization."""

import uuid
from datetime import date, timedelta

import numpy as np
from scipy.optimize import minimize
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ad_account import AdAccount
from app.models.metric import Metric


async def optimize_budget(
    workspace_id: uuid.UUID,
    total_budget: float,
    currency: str,
    optimization_goal: str,
    db: AsyncSession,
) -> dict:
    """Optimize budget allocation across channels using diminishing returns curves.

    Fits a log curve (conversions = a * ln(spend + 1) + b) for each channel
    based on historical data, then solves a constrained optimization to
    maximize total conversions/revenue within the budget.
    """
    # Get historical metrics per channel (last 30 days)
    end_date = date.today()
    start_date = end_date - timedelta(days=30)

    accounts_q = select(AdAccount).where(
        AdAccount.workspace_id == workspace_id,
        AdAccount.is_active.is_(True),
    )
    result = await db.execute(accounts_q)
    accounts = result.scalars().all()

    if not accounts:
        return {
            "id": uuid.uuid4(),
            "allocations": [],
            "total_budget": total_budget,
            "expected_improvement": 0.0,
            "confidence": 0.0,
        }

    # Gather per-channel spend vs outcome data
    channel_data = {}
    for account in accounts:
        result = await db.execute(
            select(
                func.sum(Metric.spend).label("total_spend"),
                func.sum(Metric.conversions).label("total_conversions"),
                func.sum(Metric.revenue).label("total_revenue"),
                func.sum(Metric.clicks).label("total_clicks"),
            ).where(
                Metric.ad_account_id == account.id,
                Metric.time >= start_date,
                Metric.time <= end_date,
            )
        )
        row = result.first()
        if row and row.total_spend and float(row.total_spend) > 0:
            channel_data[account.platform] = {
                "account_id": str(account.id),
                "account_name": account.account_name or account.platform,
                "spend": float(row.total_spend),
                "conversions": int(row.total_conversions or 0),
                "revenue": float(row.total_revenue or 0),
                "clicks": int(row.total_clicks or 0),
            }

    if not channel_data:
        # No historical data - distribute evenly
        n = len(accounts)
        even_budget = total_budget / n
        return {
            "id": uuid.uuid4(),
            "allocations": [
                {
                    "platform": acc.platform,
                    "account_id": str(acc.id),
                    "recommended_budget": round(even_budget, 2),
                    "expected_result": 0,
                }
                for acc in accounts
            ],
            "total_budget": total_budget,
            "expected_improvement": 0.0,
            "confidence": 0.3,
        }

    # Fit diminishing returns curves and optimize
    channels = list(channel_data.keys())
    n = len(channels)

    # Compute efficiency (outcome per dollar) for each channel
    goal_key = {
        "conversions": "conversions",
        "revenue": "revenue",
        "clicks": "clicks",
    }.get(optimization_goal, "conversions")

    efficiencies = []
    for ch in channels:
        d = channel_data[ch]
        eff = d[goal_key] / d["spend"] if d["spend"] > 0 else 0
        efficiencies.append(eff)

    efficiencies = np.array(efficiencies, dtype=float)

    # Use log-return model: outcome(x) = eff * spend * ln(x/spend + 1)
    # This models diminishing returns
    current_spends = np.array([channel_data[ch]["spend"] for ch in channels], dtype=float)

    def negative_total_outcome(budgets):
        total = 0.0
        for i, b in enumerate(budgets):
            if current_spends[i] > 0 and efficiencies[i] > 0:
                # Diminishing returns: outcome = eff * current_spend * ln(b/current_spend + 1)
                ratio = b / current_spends[i]
                total += efficiencies[i] * current_spends[i] * np.log(ratio + 1)
        return -total

    # Constraints: sum of budgets = total_budget
    constraints = {"type": "eq", "fun": lambda x: np.sum(x) - total_budget}
    bounds = [(0, total_budget) for _ in channels]
    x0 = np.full(n, total_budget / n)

    result = minimize(
        negative_total_outcome,
        x0,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
    )

    optimized_budgets = result.x
    optimized_outcome = -result.fun

    # Calculate current outcome (what you'd get with even distribution)
    current_outcome = -negative_total_outcome(current_spends * (total_budget / current_spends.sum()))
    improvement = (
        (optimized_outcome - current_outcome) / current_outcome * 100
        if current_outcome > 0
        else 0
    )

    allocations = []
    for i, ch in enumerate(channels):
        d = channel_data[ch]
        expected = efficiencies[i] * current_spends[i] * np.log(optimized_budgets[i] / current_spends[i] + 1) if current_spends[i] > 0 else 0
        allocations.append({
            "platform": ch,
            "account_id": d["account_id"],
            "account_name": d["account_name"],
            "current_spend": round(d["spend"], 2),
            "recommended_budget": round(float(optimized_budgets[i]), 2),
            "expected_result": round(float(expected), 2),
        })

    return {
        "id": uuid.uuid4(),
        "allocations": allocations,
        "total_budget": total_budget,
        "expected_improvement": round(float(improvement), 2),
        "confidence": round(min(0.95, 0.5 + len(channel_data) * 0.1), 4),
    }
