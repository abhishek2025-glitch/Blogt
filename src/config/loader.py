"""Configuration loader and management module."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, Union
import logging

from pydantic import BaseModel, Field


logger = logging.getLogger(__name__)


class PlatformConfig(BaseModel):
    """Platform-specific configuration."""
    name: str
    enabled: bool = True
    adapter_class: str
    auth_type: str = "oauth"
    credentials: Dict[str, Any] = Field(default_factory=dict)
    settings: Dict[str, Any] = Field(default_factory=dict)


class GenerationConfig(BaseModel):
    """Content generation configuration."""
    default_strategy: str = "llm"
    fallback_strategies: list[str] = Field(default_factory=lambda: ["template", "evergreen"])
    max_retries: int = 3
    parallel_generations: int = 1
    quality_threshold: float = 0.7


class AnalyticsConfig(BaseModel):
    """Analytics and learning configuration."""
    enabled: bool = True
    tracking_interval: int = 3600
    performance_window: int = 30
    learning_rate: float = 0.1
    

class SafetyConfig(BaseModel):
    """Content safety and governance configuration."""
    enabled: bool = True
    max_content_length: int = 15000
    prohibited_topics: list[str] = Field(default_factory=list)
    require_human_review: bool = False
    similarity_threshold: float = 0.85


class Config(BaseModel):
    """Main configuration model."""
    platforms: Dict[str, PlatformConfig] = Field(default_factory=dict)
    generation: GenerationConfig = Field(default_factory=GenerationConfig)
    analytics: AnalyticsConfig = Field(default_factory=AnalyticsConfig)
    safety: SafetyConfig = Field(default_factory=SafetyConfig)
    log_level: str = "INFO"
    data_dir: str = "data"
    memory_dir: str = "memory"
    
    
class ConfigLoader:
    """Loads and manages application configuration."""
    
    def __init__(self, config_dir: Optional[Union[str, Path]] = None):
        self.config_dir = Path(config_dir) if config_dir else Path("config")
        self._config_cache: Optional[Dict[str, Any]] = None
    
    def load_config(self, env: str = "default") -> Config:
        """Load configuration for specified environment."""
        if self._config_cache is None:
            self._config_cache = self._load_all_configs()
        
        config_data = self._config_cache.get(env, {})
        
        # Override with environment variables
        config_data = self._apply_env_overrides(config_data)
        
        return Config(**config_data)
    
    def _load_all_configs(self) -> Dict[str, Any]:
        """Load all configuration files and merge them."""
        configs = {}
        
        # Load base configurations
        base_configs = ["default", "platforms", "earnings_multipliers", "templates"]
        
        for config_name in base_configs:
            config_path = self.config_dir / f"{config_name}.json"
            if config_path.exists():
                try:
                    with open(config_path, 'r') as f:
                        config_data = json.load(f)
                        configs = self._deep_merge(configs, config_data)
                except Exception as e:
                    logger.error(f"Failed to load {config_path}: {e}")
        
        # Load safety rules
        safety_path = self.config_dir / "safety_rules.json"
        if safety_path.exists():
            try:
                with open(safety_path, 'r') as f:
                    safety_data = json.load(f)
                    if "safety" not in configs:
                        configs["safety"] = {}
                    configs["safety"] = self._deep_merge(configs["safety"], safety_data)
            except Exception as e:
                logger.error(f"Failed to load {safety_path}: {e}")
        
        return configs
    
    def _apply_env_overrides(self, config_data: Dict[str, Any]) -> Dict[str, Any]:
        """Apply environment variable overrides to configuration."""
        # Override individual settings
        if "LOG_LEVEL" in os.environ:
            config_data["log_level"] = os.environ["LOG_LEVEL"]
        
        if "DATA_DIR" in os.environ:
            config_data["data_dir"] = os.environ["DATA_DIR"]
        
        if "MEMORY_DIR" in os.environ:
            config_data["memory_dir"] = os.environ["MEMORY_DIR"]
        
        # Override platform configurations
        if "platforms" not in config_data:
            config_data["platforms"] = {}
        
        # Add debug platform if DEBUG_MODE is enabled
        if os.environ.get("DEBUG_MODE"):
            debug_platform = {
                "debug_platform": {
                    "enabled": True,
                    "adapter_class": "src.platforms.debug.adapter.DebugAdapter",
                    "auth_type": "none",
                    "credentials": {}
                }
            }
            config_data["platforms"].update(debug_platform)
        
        return config_data
    
    def reload_config(self) -> None:
        """Clear configuration cache to force reload."""
        self._config_cache = None
    
    def validate_config_file(self, config_path: Union[str, Path]) -> bool:
        """Validate a configuration file."""
        try:
            with open(config_path, 'r') as f:
                config_data = json.load(f)
            
            # Basic JSON validation passed
            return True
        except Exception as e:
            logger.error(f"Configuration validation failed: {e}")
            return False
    
    def _deep_merge(self, base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
        """Deep merge two dictionaries."""
        result = base.copy()
        
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result