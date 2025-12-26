"""Storage manager for file and data persistence."""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, List
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class StorageManager:
    """Manages file storage operations with directory management."""
    
    def __init__(self, base_dir: str = "data"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        
        # Create subdirectories
        self.articles_dir = self.base_dir / "articles"
        self.articles_dir.mkdir(exist_ok=True)
        
        self.metrics_dir = self.base_dir / "metrics"
        self.metrics_dir.mkdir(exist_ok=True)
        
        self.queue_dir = self.base_dir / "queue"
        self.queue_dir.mkdir(exist_ok=True)
        
        self.logs_dir = self.base_dir / "logs"
        self.logs_dir.mkdir(exist_ok=True)
        
        self.cache_dir = self.base_dir / "cache"
        self.cache_dir.mkdir(exist_ok=True)
    
    def save_article(self, article_data: Dict[str, Any], filename: Optional[str] = None) -> str:
        """Save article data to file."""
        if not filename:
            article_id = article_data.get("metadata", {}).get("platform_specific", {}).get("content_id")
            if article_id:
                filename = f"{article_id}.json"
            else:
                filename = f"article_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        file_path = self.articles_dir / filename
        
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(article_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Article saved to {file_path}")
            return str(file_path)
            
        except Exception as e:
            logger.error(f"Failed to save article: {e}")
            raise
    
    def load_article(self, article_id: str) -> Optional[Dict[str, Any]]:
        """Load article data from file."""
        file_path = self.articles_dir / f"{article_id}.json"
        
        if not file_path.exists():
            # Try to find by scanning files
            for file in self.articles_dir.glob("*.json"):
                try:
                    with open(file, 'r') as f:
                        data = json.load(f)
                        if data.get("metadata", {}).get("platform_specific", {}).get("content_id") == article_id:
                            return data
                except Exception:
                    continue
        else:
            try:
                with open(file_path, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load article {article_id}: {e}")
        
        return None
    
    def list_articles(self) -> List[Dict[str, Any]]:
        """List all saved articles."""
        articles = []
        
        for file in self.articles_dir.glob("*.json"):
            try:
                with open(file, 'r') as f:
                    article_data = json.load(f)
                articles.append(article_data)
            except Exception as e:
                logger.warning(f"Failed to read article file {file}: {e}")
                continue
        
        return articles
    
    def save_metrics(self, metrics_data: Dict[str, Any], platform: str, article_id: str) -> str:
        """Save performance metrics."""
        filename = f"{platform}_{article_id}_{datetime.now().strftime('%Y%m%d')}.json"
        file_path = self.metrics_dir / filename
        
        try:
            # Add metadata
            metrics_data.update({
                "platform": platform,
                "article_id": article_id,
                "saved_at": datetime.utcnow().isoformat()
            })
            
            with open(file_path, 'w') as f:
                json.dump(metrics_data, f, indent=2)
            
            logger.info(f"Metrics saved to {file_path}")
            return str(file_path)
            
        except Exception as e:
            logger.error(f"Failed to save metrics: {e}")
            raise
    
    def load_metrics(self, platform: str, article_id: str, date: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Load performance metrics."""
        if date:
            pattern = f"{platform}_{article_id}_{date}.json"
            file_path = self.metrics_dir / pattern
            if not file_path.exists():
                return None
        else:
            # Find latest metrics file
            files = list(self.metrics_dir.glob(f"{platform}_{article_id}_*.json"))
            if not files:
                return None
            file_path = max(files, key=lambda x: x.stat().st_mtime)
        
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load metrics: {e}")
            return None
    
    def save_to_queue(self, item_data: Dict[str, Any]) -> str:
        """Save item to processing queue."""
        filename = f"queue_item_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}.json"
        file_path = self.queue_dir / filename
        
        try:
            with open(file_path, 'w') as f:
                json.dump(item_data, f)
            
            return str(file_path)
            
        except Exception as e:
            logger.error(f"Failed to save queue item: {e}")
            raise
    
    def load_queue(self) -> List[Dict[str, Any]]:
        """Load all items from queue."""
        queue_items = []
        
        for file in self.queue_dir.glob("*.json"):
            try:
                with open(file, 'r') as f:
                    item_data = json.load(f)
                    item_data["_queue_file"] = str(file)
                    queue_items.append(item_data)
            except Exception as e:
                logger.warning(f"Failed to load queue item {file}: {e}")
                continue
        
        return queue_items
    
    def remove_from_queue(self, queue_file: str) -> bool:
        """Remove processed item from queue."""
        try:
            file_path = Path(queue_file)
            if file_path.exists():
                file_path.unlink()
                return True
        except Exception as e:
            logger.error(f"Failed to remove queue item: {e}")
        
        return False