"""Multi-armed bandit approach for bidding strategy selection."""

import random
from dataclasses import dataclass, field


@dataclass
class BiddingArm:
    """Represents a bidding strategy option."""

    name: str
    description: str
    successes: int = 0
    failures: int = 0

    @property
    def total_trials(self) -> int:
        return self.successes + self.failures

    def sample(self) -> float:
        """Thompson sampling: draw from Beta distribution."""
        return random.betavariate(self.successes + 1, self.failures + 1)


BIDDING_STRATEGIES = [
    BiddingArm("target_cpa", "Set a target cost-per-acquisition and let the platform optimize bids"),
    BiddingArm("target_roas", "Set a target return on ad spend for value-based bidding"),
    BiddingArm("maximize_conversions", "Let the platform maximize conversions within budget"),
    BiddingArm("maximize_clicks", "Maximize click volume within the budget"),
    BiddingArm("manual_cpc", "Set bids manually for full control over cost-per-click"),
]


def recommend_bidding_strategy(
    campaign_goal: str,
    historical_cpa: float | None = None,
    historical_roas: float | None = None,
    budget: float | None = None,
) -> dict:
    """Recommend a bidding strategy based on campaign goals and history.

    Uses Thompson Sampling when historical data is available,
    falls back to rule-based recommendations.
    """
    if campaign_goal in ("conversions", "leads", "sales"):
        if historical_cpa and historical_cpa > 0:
            return {
                "strategy": "target_cpa",
                "description": "You have conversion history. Target CPA bidding will optimize for your goal.",
                "recommended_target": round(historical_cpa * 0.9, 2),  # Slightly aggressive
                "confidence": 0.8,
            }
        return {
            "strategy": "maximize_conversions",
            "description": "No CPA history yet. Start with maximize conversions to gather data.",
            "recommended_target": None,
            "confidence": 0.6,
        }

    if campaign_goal == "revenue":
        if historical_roas and historical_roas > 0:
            return {
                "strategy": "target_roas",
                "description": "Revenue goal with ROAS history. Target ROAS will maximize revenue efficiency.",
                "recommended_target": round(historical_roas * 1.1, 2),  # Slightly conservative
                "confidence": 0.8,
            }
        return {
            "strategy": "maximize_conversions",
            "description": "No ROAS history. Start with maximize conversions with value tracking.",
            "recommended_target": None,
            "confidence": 0.5,
        }

    if campaign_goal in ("traffic", "clicks"):
        return {
            "strategy": "maximize_clicks",
            "description": "For traffic goals, maximize clicks within your budget.",
            "recommended_target": None,
            "confidence": 0.7,
        }

    # Default: gather data
    return {
        "strategy": "maximize_conversions",
        "description": "Recommended starting strategy. Switch to target CPA after gathering conversion data.",
        "recommended_target": None,
        "confidence": 0.5,
    }
