"""Multi-platform publishing engine."""

import time
from typing import Dict, List, Optional, Tuple
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..content.strategies import GeneratedContent
from ..platforms.base_adapter import BasePlatformAdapter, PublishingResult
from ..platforms.utils.platform_factory import PlatformFactory
from ..shared.error_handler import ErrorHandler
from ..storage.storage_manager import StorageManager


logger = logging.getLogger(__name__)


class MultiPlatformPublisher:
    """Handles publishing to multiple platforms simultaneously."""
    
    def __init__(self, config: Dict[str, Any], storage_manager: StorageManager):
        self.config = config
        self.storage_manager = storage_manager
        self.platforms: Dict[str, BasePlatformAdapter] = {}
        self.error_handler = ErrorHandler()
        self.max_workers = config.get("max_concurrent_publish", 3)
        
        # Initialize platforms from configuration
        self.initialize_platforms()
    
    def initialize_platforms(self) -> None:
        """Initialize platform adapters from configuration."""
        platform_configs = self.config.get("platforms", {})
        
        for platform_name, platform_config in platform_configs.items():
            if not platform_config.get("enabled", True):
                logger.info(f"Platform {platform_name} is disabled")
                continue
            
            try:
                adapter = PlatformFactory.get_adapter(
                    platform_name,
                    platform_config.get("credentials", {})
                )
                
                if adapter:
                    # Update adapter configuration
                    adapter_config = platform_config.get("settings", {})
                    adapter.update_config(adapter_config)
                    
                    if adapter.authenticate():
                        self.platforms[platform_name] = adapter
                        logger.info(f"Platform {platform_name} initialized successfully")
                    else:
                        logger.warning(f"Failed to authenticate {platform_name}")
                else:
                    logger.warning(f"Failed to create adapter for {platform_name}")
                    
            except Exception as e:
                logger.error(f"Error initializing platform {platform_name}: {e}")
                continue
        
        if not self.platforms:
            logger.warning("No platforms successfully initialized")
    
    def publish_content(
        self,
        content: GeneratedContent,
        platforms: Optional[List[str]] = None,
        publish_mode: str = "simultaneous"
    ) -> List[PublishingResult]:
        """
        Publish content to specified platforms.
        
        Args:
            content: Generated content to publish
            platforms: List of platform names (None for all enabled)
            publish_mode: "simultaneous" or "sequential"
            
        Returns:
            List of publishing results
        """
        if not platforms:
            platforms = list(self.platforms.keys())
        
        # Filter to available platforms
        valid_platforms = [p for p in platforms if p in self.platforms]
        
        if not valid_platforms:
            logger.error("No valid platforms available for publishing")
            return []
        
        results = []
        
        if publish_mode == "simultaneous":
            results = self._publish_simultaneously(content, valid_platforms)
        else:
            results = self._publish_sequentially(content, valid_platforms)
        
        # Save publishing results
        self._save_publishing_results(content, results)
        
        return results
    
    def _publish_simultaneously(
        self,
        content: GeneratedContent,
        platforms: List[str]
    ) -> List[PublishingResult]:
        """Publish to multiple platforms simultaneously."""
        results = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all publishing tasks
            future_to_platform = {
                executor.submit(
                    self._publish_to_single_platform,
                    content,
                    platform
                ): platform
                for platform in platforms
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_platform):
                platform = future_to_platform[future]
                try:
                    result = future.result()
                    results.append(result)
                    
                    if result.success:
                        logger.info(f"Successfully published to {platform}")
                    else:
                        logger.error(f"Failed to publish to {platform}: {result.error_message}")
                        
                except Exception as e:
                    logger.error(f"Platform {platform} publishing failed: {e}")
                    error_result = PublishingResult(
                        success=False,
                        platform=platform,
                        error_message=str(e)
                    )
                    results.append(error_result)
        
        return results
    
    def _publish_sequentially(
        self,
        content: GeneratedContent,
        platforms: List[str]
    ) -> List[PublishingResult]:
        """Publish to platforms one at a time."""
        results = []
        
        for platform in platforms:
            try:
                result = self._publish_to_single_platform(content, platform)
                results.append(result)
                
                if result.success:
                    logger.info(f"Successfully published to {platform}")
                else:
                    logger.error(f"Failed to publish to {platform}: {result.error_message}")
                
                # Rate limiting between platforms
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Platform {platform} publishing failed: {e}")
                error_result = PublishingResult(
                    success=False,
                    platform=platform,
                    error_message=str(e)
                )
                results.append(error_result)
        
        return results
    
    def _publish_to_single_platform(
        self,
        content: GeneratedContent,
        platform_name: str
    ) -> PublishingResult:
        """Publish content to a single platform."""
        if platform_name not in self.platforms:
            return PublishingResult(
                success=False,
                platform=platform_name,
                error_message=f"Platform not available: {platform_name}"
            )
        
        adapter = self.platforms[platform_name]
        
        try:
            # Format content for platform
            platform_content = adapter.format_content(content)
            
            # Publish content
            result = adapter.publish_content(platform_content)
            
            # Update result with metadata
            if hasattr(content, 'metadata'):
                result.raw_response = content.metadata
            
            return result
            
        except Exception as e:
            self.error_handler.handle_error(f"{platform_name} publishing error: {e}")
            return PublishingResult(
                success=False,
                platform=platform_name,
                error_message=str(e)
            )
    
    def _save_publishing_results(self, content: GeneratedContent, results: List[PublishingResult]) -> None:
        """Save publishing results to storage."""
        try:
            content_id = None
            if hasattr(content.metadata, 'platform_specific'):
                content_id = content.metadata.platform_specific.get('content_id')
            
            publication_data = {
                "content_id": content_id,
                "original_content": {
                    "title": content.metadata.title if content.metadata else "Unknown",
                    "topic": getattr(content.metadata, 'topic', 'Unknown'),
                    "quality_score": getattr(content, 'quality_score', 0)
                },
                "publishing_results": [result.to_dict() for result in results],
                "published_at": time.time()
            }
            
            self.storage_manager.save_article(publication_data)
            
            for result in results:
                if result.success and result.article_id:
                    # Save individual article metrics
                    self.storage_manager.save_metrics(
                        result.metrics,
                        result.platform,
                        result.article_id
                    )
        
        except Exception as e:
            logger.error(f"Failed to save publishing results: {e}")
    
    def get_platform_status(self) -> Dict[str, str]:
        """Get status of all configured platforms."""
        status = {}
        
        for platform_name, adapter in self.platforms.items():
            try:
                if adapter.health_check():
                    status[platform_name] = "healthy"
                else:
                    status[platform_name] = "unhealthy"
            except Exception:
                status[platform_name] = "error"
        
        return status
    
    def list_available_platforms(self) -> List[str]:
        """List all available platforms."""
        return list(self.platforms.keys())
    
    def remove_platform(self, platform_name: str) -> bool:
        """Remove a platform from the publisher."""
        if platform_name in self.platforms:
            del self.platforms[platform_name]
            logger.info(f"Removed platform: {platform_name}")
            return True
        
        return False