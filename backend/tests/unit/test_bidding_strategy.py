"""Tests for bidding strategy recommendations."""

from app.ml.bidding_strategy import recommend_bidding_strategy


def test_conversions_goal_with_cpa_history():
    result = recommend_bidding_strategy(
        campaign_goal="conversions",
        historical_cpa=15.0,
    )
    assert result["strategy"] == "target_cpa"
    assert result["recommended_target"] == 13.5  # 15 * 0.9
    assert result["confidence"] == 0.8


def test_conversions_goal_without_history():
    result = recommend_bidding_strategy(campaign_goal="conversions")
    assert result["strategy"] == "maximize_conversions"
    assert result["confidence"] == 0.6


def test_revenue_goal_with_roas_history():
    result = recommend_bidding_strategy(
        campaign_goal="revenue",
        historical_roas=4.0,
    )
    assert result["strategy"] == "target_roas"
    assert result["recommended_target"] == 4.4  # 4.0 * 1.1


def test_traffic_goal():
    result = recommend_bidding_strategy(campaign_goal="traffic")
    assert result["strategy"] == "maximize_clicks"


def test_unknown_goal_defaults():
    result = recommend_bidding_strategy(campaign_goal="brand_awareness")
    assert result["strategy"] == "maximize_conversions"
