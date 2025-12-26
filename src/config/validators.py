"""Configuration validation module."""

import re
from typing import Any, Dict, List, Optional
import logging
from pathlib import Path

from .loader import Config


logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Raised when configuration validation fails."""
    pass


class ConfigValidator:
    """Validates configuration data."""
    
    def __init__(self, config: Config):
        self.config = config
        self.errors: List[str] = []
    
    def validate(self) -> bool:
        """Run all validation checks."""
        self.errors = []
        
        self._validate_platforms()
        self._validate_generation_settings()
        self._validate_analytics_config()
        self._validate_safety_rules()
        self._validate_file_paths()
        
        return len(self.errors) == 0
    
    def get_errors(self) -> List[str]:
        """Get list of validation errors."""
        return self.errors
    
    def _validate_platforms(self) -> None:
        """Validate platform configurations."""
        if not self.config.platforms:
            self.errors.append("No platforms configured")
            return
        
        active_platforms = 0
        for platform_name, platform_config in self.config.platforms.items():
            # Validate platform name
            if not re.match(r'^[a-zA-Z0-9_-]+$', platform_name):
                self.errors.append(f"Invalid platform name '{platform_name}'")
                continue
            
            # Validate adapter class
            if not platform_config.adapter_class:
                self.errors.append(f"No adapter class specified for platform '{platform_name}'")
            elif not self._is_valid_python_class_path(platform_config.adapter_class):
                self.errors.append(f"Invalid adapter class path for platform '{platform_name}'")
            
            # Validate auth type
            if platform_config.auth_type not in ["oauth", "api_key", "none"]:
                self.errors.append(f"Invalid auth type for platform '{platform_name}'")
            
            if platform_config.enabled:
                active_platforms += 1
                
                # Check credentials for OAuth platforms
                if platform_config.auth_type in ["oauth", "api_key"] and not platform_config.credentials:
                    self.errors.append(f"No credentials for enabled platform '{platform_name}'")
        
        if active_platforms == 0:
            self.errors.append("No platforms are enabled")
    
    def _validate_generation_settings(self) -> None:
        """Validate generation configuration."""
        gen_config = self.config.generation
        
        if gen_config.max_retries < 0 or gen_config.max_retries > 10:
            self.errors.append("max_retries must be between 0 and 10")
        
        if gen_config.parallel_generations < 1 or gen_config.parallel_generations > 10:
            self.errors.append("parallel_generations must be between 1 and 10")
        
        if gen_config.quality_threshold < 0.0 or gen_config.quality_threshold > 1.0:
            self.errors.append("quality_threshold must be between 0.0 and 1.0")
        
        valid_strategies = ["llm", "template", "evergreen", "hybrid"]
        if gen_config.default_strategy not in valid_strategies:
            self.errors.append(f"default_strategy must be one of {valid_strategies}")
        
        for strategy in gen_config.fallback_strategies:
            if strategy not in valid_strategies:
                self.errors.append(f"Invalid fallback strategy: {strategy}")
    
    def _validate_analytics_config(self) -> None:
        """Validate analytics configuration."""
        if not self.config.analytics.enabled:
            logger.warning("Analytics is disabled")
            return
        
        analytics = self.config.analytics
        
        if analytics.tracking_interval < 60:
            self.errors.append("tracking_interval must be at least 60 seconds")
        
        if analytics.performance_window < 1 or analytics.performance_window > 365:
            self.errors.append("performance_window must be between 1 and 365 days")
        
        if analytics.learning_rate < 0.0 or analytics.learning_rate > 1.0:
            self.errors.append("learning_rate must be between 0.0 and 1.0")
    
    def _validate_safety_rules(self) -> None:
        """Validate safety rules."""
        if not self.config.safety.enabled:
            logger.warning("Safety rules are disabled")
            return
        
        safety = self.config.safety
        
        if safety.max_content_length < 100:
            self.errors.append("max_content_length must be at least 100 characters")
        
        if safety.max_content_length > 50000:
            self.errors.append("max_content_length is too large (> 50000)")
        
        if safety.similarity_threshold < 0.0 or safety.similarity_threshold > 1.0:
            self.errors.append("similarity_threshold must be between 0.0 and 1.0")
    
    def _validate_file_paths(self) -> None:
        """Validate required file paths."""
        try:
            # Check if directories exist or can be created
            data_dir = Path(self.config.data_dir)
            memory_dir = Path(self.config.memory_dir)
            
            for directory in [data_dir, memory_dir]:
                if not directory.exists() and not directory.parent.exists():
                    self.errors.append(f"Parent directory for {directory} does not exist")
        except Exception as e:
            self.errors.append(f"Path validation error: {e}")
    
    def _is_valid_python_class_path(self, class_path: str) -> bool:
        """Check if a string is a valid Python class path."""
        # Basic validation for module.class format
        pattern = r'^[a-zA-Z_][a-zA-Z0-9_]*(\.[a-zA-Z_][a-zA-Z0-9_]*)*\.[a-zA-Z_][a-zA-Z0-9_]*$'
        return bool(re.match(pattern, class_path))
    
    def validate_required_credential(self, credential_name: str, credential_value: Optional[str]) -> bool:
        """Validate a required credential."""
        if not credential_value or not credential_value.strip():
            self.errors.append(f"Required credential '{credential_name}' is missing or empty")
            return False
        
        # Additional validation for specific credentials
        if credential_name == "MEDIUM_TOKEN" and credential_value:
            if len(credential_value) < 10:
                self.errors.append("MEDIUM_TOKEN appears to be too short")
        
        return True