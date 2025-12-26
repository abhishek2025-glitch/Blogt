"""Factory for creating platform adapters."""

from typing import Dict, Any, Optional, Type
import logging

from ..base_adapter import BasePlatformAdapter
from ..medium.adapter import MediumAdapter


logger = logging.getLogger(__name__)


class PlatformFactory:
    """Factory for creating platform adapter instances."""
    
    # Registry of available platform adapters
    _platform_registry = {
        "medium": MediumAdapter,
        "medium.com": MediumAdapter,
    }
    
    @classmethod
    def register_adapter(cls, platform_name: str, adapter_class: Type[BasePlatformAdapter]) -> None:
        """Register a new platform adapter."""
        cls._platform_registry[platform_name.lower()] = adapter_class
        logger.info(f"Registered platform adapter: {platform_name}")
    
    @classmethod
    def get_adapter(cls, platform_name: str, credentials: Dict[str, Any]) -> Optional[BasePlatformAdapter]:
        """Get platform adapter instance."""
        adapter_class = cls._platform_registry.get(platform_name.lower())
        
        if not adapter_class:
            logger.error(f"No adapter found for platform: {platform_name}")
            return None
        
        try:
            adapter = adapter_class(credentials)
            if adapter.validate_credentials():
                return adapter
            else:
                logger.warning(f"Invalid credentials for platform: {platform_name}")
                return None
        except Exception as e:
            logger.error(f"Failed to create adapter for {platform_name}: {e}")
            return None
    
    @classmethod
    def list_available_platforms(cls) -> list:
        """List all registered platform adapters."""
        return list(cls._platform_registry.keys())
    
    @classmethod
    def create_adapters_from_config(cls, platform_configs: Dict[str, Dict[str, Any]]) -> Dict[str, BasePlatformAdapter]:
        """Create adapter instances from configuration."""
        adapters = {}
        
        for platform_name, platform_config in platform_configs.items():
            if not platform_config.get("enabled", True):
                logger.debug(f"Platform {platform_name} is disabled")
                continue
            
            credentials = platform_config.get("credentials", {})
            adapter = cls.get_adapter(platform_name, credentials)
            
            if adapter:
                # Update adapter config
                adapter_config = platform_config.get("settings", {})
                adapter.update_config(adapter_config)
                
                adapters[platform_name] = adapter
                logger.info(f"Created adapter for platform: {platform_name}")
            else:
                logger.warning(f"Failed to create adapter for platform: {platform_name}")
        
        return adapters