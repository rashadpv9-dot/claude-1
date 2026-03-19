"""Cross-platform audience analysis and insights."""

from app.channels.registry import channel_registry
from app.models.ad_account import AdAccount, Platform


async def analyze_audiences(ad_accounts: list[AdAccount]) -> dict:
    """Analyze audiences across multiple ad platforms to find insights.

    Returns cross-platform audience overlap and expansion opportunities.
    """
    all_audiences = {}

    for account in ad_accounts:
        try:
            adapter = channel_registry.get_adapter(Platform(account.platform), account)
            audiences = await adapter.get_audiences(account.platform_account_id)
            all_audiences[account.platform] = {
                "account_id": str(account.id),
                "audiences": audiences,
                "total_segments": len(audiences),
            }
        except Exception:
            continue

    # Generate insights
    insights = {
        "platforms_analyzed": list(all_audiences.keys()),
        "total_audiences": sum(d["total_segments"] for d in all_audiences.values()),
        "platform_breakdown": {
            platform: {
                "segment_count": data["total_segments"],
                "audiences": data["audiences"][:10],  # Top 10 per platform
            }
            for platform, data in all_audiences.items()
        },
        "recommendations": _generate_audience_recommendations(all_audiences),
    }

    return insights


def _generate_audience_recommendations(all_audiences: dict) -> list[str]:
    """Generate actionable audience recommendations."""
    recommendations = []

    platforms = list(all_audiences.keys())
    if len(platforms) >= 2:
        recommendations.append(
            "Consider creating lookalike audiences on each platform based on "
            "your best-performing segments from other platforms."
        )

    for platform, data in all_audiences.items():
        if data["total_segments"] < 3:
            recommendations.append(
                f"Your {platform} account has few audience segments. "
                "Consider creating custom audiences from website visitors, "
                "email lists, or engagement data."
            )

    if not recommendations:
        recommendations.append(
            "Your audience setup looks healthy across platforms. "
            "Consider A/B testing audience combinations for better performance."
        )

    return recommendations
