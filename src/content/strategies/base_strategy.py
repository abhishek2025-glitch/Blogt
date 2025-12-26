"""Base content generation strategy interface."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import logging


logger = logging.getLogger(__name__)


class ContentMetadata:
    """Represents article metadata."""
    
    def __init__(self):
        self.title: Optional[str] = None
        self.description: Optional[str] = None
        self.tags: list[str] = []
        self.topic: Optional[str] = None
        self.earnings_multiplier: float = 1.0
        self.publish_at: Optional[str] = None
        self.platform_specific: Dict[str, Any] = {}


class GeneratedContent:
    """Represents generated content."""
    
    def __init__(self, content: str, metadata: Optional[ContentMetadata] = None):
        self.content = content
        self.metadata = metadata or ContentMetadata()
        self.quality_score: float = 0.0
        self.generation_time: float = 0.0
        self.strategy_used: Optional[str] = None


class GenerationParams:
    """Parameters for content generation."""
    
    def __init__(self):
        self.topic: Optional[str] = None
        self.keywords: list[str] = []
        self.target_length: int = 1500
        self.earnings_multiplier: float = 1.0
        self.platform_requirements: Dict[str, Any] = {}
        self.previous_attempts: int = 0


class BaseStrategy(ABC):
    """Base interface for all content generation strategies."""
    
    def __init__(self, name: str):
        self.name = name
        self.logger = logging.getLogger(f"{__name__}.{name}")
    
    @abstractmethod
    def generate(self, params: GenerationParams) -> Optional[GeneratedContent]:
        """
        Generate content based on the provided parameters.
        
        Args:
            params: Generation parameters
            
        Returns:
            Generated content or None if generation fails
        """
        pass
    
    @abstractmethod
    def can_generate(self, params: GenerationParams) -> bool:
        """
        Check if this strategy can generate content for the given parameters.
        
        Args:
            params: Generation parameters
            
        Returns:
            True if the strategy can generate, False otherwise
        """
        pass
    
    def validate_content(self, content: GeneratedContent) -> bool:
        """
        Validate generated content.
        
        Args:
            content: Generated content to validate
            
        Returns:
            True if content is valid, False otherwise
        """
        if not content.content or len(content.content.strip()) < 100:
            self.logger.warning("Generated content too short")
            return False
        
        if not content.metadata.title or len(content.metadata.title.strip()) < 10:
            self.logger.warning("Generated content has no/short title")
            return False
        
        if content.quality_score < 0.3:
            self.logger.warning(f"Content quality score too low: {content.quality_score}")
            return False
        
        return True