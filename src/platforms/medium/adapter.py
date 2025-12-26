"""Medium platform adapter for content publishing."""

import json
from typing import Dict, Any, Optional, List
import requests
import logging

from ..base_adapter import BasePlatformAdapter, PlatformContent, PublishingResult
from .auth import MediumAuth
from .publisher import MediumPublisher


logger = logging.getLogger(__name__)


class MediumAdapter(BasePlatformAdapter):
    """Medium platform adapter implementation."""
    
    def __init__(self, credentials: Dict[str, Any]):
        super().__init__("medium", credentials)
        self.auth = MediumAuth(credentials)
        self.publisher = MediumPublisher(self.auth)
        self.api_base = "https://api.medium.com/v1"
    
    def authenticate(self) -> bool:
        """Authenticate with Medium API."""
        try:
            if not self.auth.validate_credentials():
                self.logger.error("Invalid Medium credentials")
                return False
            
            user_info = self.auth.get_user_info()
            if user_info:
                self.config["user_id"] = user_info.get("id")
                self.config["username"] = user_info.get("username")
                self.logger.info(f"Authenticated as {self.config['username']}")
                return True
            
            self.logger.error("Failed to authenticate with Medium")
            return False
            
        except Exception as e:
            self.logger.error(f"Medium authentication failed: {e}")
            return False
    
    def publish_content(self, content: PlatformContent) -> PublishingResult:
        """Publish content to Medium."""
        return self.publisher.publish(content)
    
    def format_content(self, generated_content: object) -> PlatformContent:
        """Format generated content for Medium."""
        # Convert metadata to Medium format
        metadata = generated_content.metadata
        
        # Set publish status based on configuration
        publish_status = "draft"
        if hasattr(self.config, 'auto_publish') and self.config['auto_publish']:
            publish_status = "public"
        
        # Format tags for Medium (lowercase, no spaces)
        formatted_tags = []
        if metadata.tags:
            formatted_tags = [tag.lower().replace(' ', '-') for tag in metadata.tags]
        
        platform_content = PlatformContent(
            title=metadata.title or "Untitled Article",
            content=generated_content.content,
            description=metadata.description,
            tags=formatted_tags[:5],  # Medium limits to 5 tags
            publish_status=publish_status  # draft, public, or unlisted
        )
        
        # Add platform-specific metadata
        if metadata.platform_specific:
            platform_content.platform_specific = metadata.platform_specific.copy()
        
        return platform_content
    
    def get_platform_metrics(self, article_id: str) -> Dict[str, Any]:
        """Get performance metrics for a Medium article."""
        return self.publisher.get_article_stats(article_id)
    
    def get_platform_identifier(self) -> str:
        """Get unique Medium platform identifier."""
        return "medium.com"
    
    def get_publications(self) -> List[Dict[str, Any]]:
        """Get list of Medium publications user can publish to."""
        return self.auth.get_user_publications()
    
    def publish_to_publication(self, content: PlatformContent, publication_id: str) -> PublishingResult:
        """Publish content to a specific Medium publication."""
        return self.publisher.publish(content, publication_id=publication_id)