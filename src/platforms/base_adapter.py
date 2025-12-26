"""Base platform adapter interface for content publishing."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging


logger = logging.getLogger(__name__)


class PublishingResult:
    """Result of publishing operation."""
    
    def __init__(self, success: bool, platform: str, article_id: Optional[str] = None,
                 url: Optional[str] = None, metrics: Optional[Dict[str, Any]] = None,
                 error_message: Optional[str] = None):
        self.success = success
        self.platform = platform
        self.article_id = article_id
        self.url = url
        self.metrics = metrics or {}
        self.error_message = error_message
        self.published_at = datetime.utcnow().isoformat()
        self.raw_response = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return {
            "success": self.success,
            "platform": self.platform,
            "article_id": self.article_id,
            "url": self.url,
            "metrics": self.metrics,
            "error_message": self.error_message,
            "published_at": self.published_at,
            "raw_response": self.raw_response
        }


class PlatformContent:
    """Platform-formatted content structure."""
    
    def __init__(self, title: str, content: str, description: Optional[str] = None,
                 tags: Optional[List[str]] = None, canonical_url: Optional[str] = None,
                 publish_status: str = "draft", featured_image: Optional[str] = None):
        self.title = title
        self.content = content
        self.description = description
        self.tags = tags or []
        self.canonical_url = canonical_url
        self.publish_status = publish_status  # draft, public, unlisted
        self.featured_image = featured_image
        self.platform_specific: Dict[str, Any] = {}


class BasePlatformAdapter(ABC):
    """Base interface for all platform adapters."""
    
    def __init__(self, platform_name: str, credentials: Dict[str, Any]):
        self.platform_name = platform_name
        self.credentials = credentials
        self.config: Dict[str, Any] = {}
        self.logger = logging.getLogger(f"{__name__}.{platform_name}")
    
    @abstractmethod
    def authenticate(self) -> bool:
        """
        Authenticate with the platform.
        
        Returns:
            True if authentication successful, False otherwise
        """
        pass
    
    @abstractmethod
    def publish_content(self, content: PlatformContent) -> PublishingResult:
        """
        Publish content to the platform.
        
        Args:
            content: Platform-formatted content
            
        Returns:
            Publishing result with success/failure details
        """
        pass
    
    @abstractmethod
    def format_content(self, generated_content: object) -> PlatformContent:
        """
        Format generated content for platform-specific requirements.
        
        Args:
            generated_content: Generated content object
            
        Returns:
            PlatformContent formatted for the specific platform
        """
        pass
    
    @abstractmethod
    def get_platform_metrics(self, article_id: str) -> Dict[str, Any]:
        """
        Get performance metrics for a published article.
        
        Args:
            article_id: Platform-specific article identifier
            
        Returns:
            Metrics dictionary with performance data
        """
        pass
    
    def validate_credentials(self) -> bool:
        """
        Validate platform credentials.
        
        Returns:
            True if credentials are valid, False otherwise
        """
        return bool(self.credentials)
    
    def update_config(self, config: Dict[str, Any]) -> None:
        """Update platform-specific configuration."""
        self.config.update(config)
    
    def is_available(self) -> bool:
        """Check if platform is available for publishing."""
        return self.validate_credentials()
    
    @abstractmethod
    def get_platform_identifier(self) -> str:
        """Get unique platform identifier."""
        pass
    
    def health_check(self) -> bool:
        """Perform platform health check."""
        try:
            # Basic health check - can be overridden by platforms
            return self.is_available()
        except Exception as e:
            self.logger.error(f"Health check failed for {self.platform_name}: {e}")
            return False