"""AI-powered ad creative generation using Claude API."""

import json

import anthropic

from app.config import settings
from app.schemas.ai import CreativeSuggestion, CreativeSuggestResponse

SYSTEM_PROMPT = """You are an expert digital advertising copywriter. You create high-performing
ad copy for paid social and search campaigns. Your copy is:
- Attention-grabbing with strong hooks
- Benefit-focused, not feature-focused
- Action-oriented with clear CTAs
- Platform-aware (different styles for different platforms)
- Compliant with ad platform policies (no misleading claims)

You always return structured JSON output."""


async def generate_creative_suggestions(
    campaign_objective: str,
    target_audience: str,
    brand_guidelines: str | None = None,
    existing_copy: str | None = None,
    platform: str | None = None,
    num_variations: int = 3,
) -> CreativeSuggestResponse:
    """Generate ad creative suggestions using Claude."""
    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    platform_context = ""
    if platform:
        platform_guidelines = {
            "google_ads": "Google Search Ads: Headlines max 30 chars, descriptions max 90 chars. Focus on keywords and search intent.",
            "meta_ads": "Meta/Facebook/Instagram Ads: Conversational tone, visual-first. Primary text up to 125 chars for best performance.",
            "tiktok_ads": "TikTok Ads: Authentic, trend-aware, casual tone. Short punchy copy. Appeal to younger demographics.",
            "linkedin_ads": "LinkedIn Ads: Professional tone, B2B focused. Emphasize business outcomes and ROI.",
            "twitter_ads": "Twitter/X Ads: Concise, timely, conversational. Max 280 chars. Use hashtags sparingly.",
            "snapchat_ads": "Snapchat Ads: Fun, visual, casual. Very short copy. Appeal to Gen Z.",
        }
        platform_context = f"\nPlatform: {platform_guidelines.get(platform, platform)}"

    user_prompt = f"""Generate {num_variations} ad creative variations for the following campaign:

**Objective:** {campaign_objective}
**Target Audience:** {target_audience}
{f'**Brand Guidelines:** {brand_guidelines}' if brand_guidelines else ''}
{f'**Existing Copy (improve on this):** {existing_copy}' if existing_copy else ''}
{platform_context}

Return a JSON array with {num_variations} objects, each containing:
- "headline": string (the ad headline)
- "body_text": string (the ad body/description)
- "cta": string (call-to-action text)
- "reasoning": string (brief explanation of why this variation works)

Return ONLY the JSON array, no other text."""

    message = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    response_text = message.content[0].text

    # Parse the JSON response
    try:
        suggestions_data = json.loads(response_text)
    except json.JSONDecodeError:
        # Try to extract JSON from the response
        start = response_text.find("[")
        end = response_text.rfind("]") + 1
        if start >= 0 and end > start:
            suggestions_data = json.loads(response_text[start:end])
        else:
            suggestions_data = []

    suggestions = [
        CreativeSuggestion(
            headline=s.get("headline", ""),
            body_text=s.get("body_text", ""),
            cta=s.get("cta", ""),
            reasoning=s.get("reasoning", ""),
        )
        for s in suggestions_data
    ]

    return CreativeSuggestResponse(suggestions=suggestions, platform=platform)
