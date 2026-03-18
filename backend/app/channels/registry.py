"""Registry mapping platforms to their adapter and auth handler implementations."""

from app.channels.base import ChannelAdapter, ChannelAuthHandler
from app.models.ad_account import AdAccount, Platform


class ChannelRegistry:
    _adapters: dict[Platform, type[ChannelAdapter]] = {}
    _auth_handlers: dict[Platform, type[ChannelAuthHandler]] = {}

    @classmethod
    def register(cls, platform: Platform, adapter_cls: type[ChannelAdapter], auth_cls: type[ChannelAuthHandler]):
        cls._adapters[platform] = adapter_cls
        cls._auth_handlers[platform] = auth_cls

    @classmethod
    def get_adapter(cls, platform: Platform, ad_account: AdAccount) -> ChannelAdapter:
        adapter_cls = cls._adapters.get(platform)
        if not adapter_cls:
            raise ValueError(f"No adapter registered for platform: {platform}")
        return adapter_cls(ad_account=ad_account)

    @classmethod
    def get_auth_handler(cls, platform: Platform) -> ChannelAuthHandler:
        auth_cls = cls._auth_handlers.get(platform)
        if not auth_cls:
            raise ValueError(f"No auth handler registered for platform: {platform}")
        return auth_cls()


channel_registry = ChannelRegistry()


def _register_adapters():
    """Register all available platform adapters."""
    from app.channels.google_ads.adapter import GoogleAdsAdapter
    from app.channels.google_ads.auth import GoogleAdsAuthHandler
    from app.channels.meta_ads.adapter import MetaAdsAdapter
    from app.channels.meta_ads.auth import MetaAdsAuthHandler

    channel_registry.register(Platform.GOOGLE_ADS, GoogleAdsAdapter, GoogleAdsAuthHandler)
    channel_registry.register(Platform.META_ADS, MetaAdsAdapter, MetaAdsAuthHandler)


_register_adapters()
