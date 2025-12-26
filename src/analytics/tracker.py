"""Analytics tracking and performance monitoring."""

import json
import time
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging

from ..storage.storage_manager import StorageManager


logger = logging.getLogger(__name__)


class AnalyticsTracker:
    """Tracks and analyzes content performance across platforms."""
    
    def __init__(self, storage_manager: StorageManager):
        self.storage_manager = storage_manager
        self.tracking_history = []
    
    def track_performance(self, article_id: str, platform: str, metrics: Dict[str, Any]) -> None:
        """Track performance metrics for an article."""
        tracking_entry = {
            "article_id": article_id,
            "platform": platform,
            "timestamp": datetime.utcnow().isoformat(),
            "metrics": metrics,
            "tracking_id": f"{article_id}_{platform}_{int(time.time())}"
        }
        
        self.tracking_history.append(tracking_entry)
        
        # Save to persistent storage
        try:
            self.storage_manager.save_metrics(metrics, platform, article_id)
            logger.info(f"Tracked performance for {article_id} on {platform}")
        except Exception as e:
            logger.error(f"Failed to save metrics: {e}")
    
    def get_article_performance(self, article_id: str, days: int = 30) -> Dict[str, Any]:
        """Get comprehensive performance data for an article."""
        articles = self.storage_manager.list_articles()
        
        article_data = None
        for article in articles:
            content_id = article.get("metadata", {}).get("platform_specific", {}).get("content_id")
            if content_id == article_id:
                article_data = article
                break
        
        if not article_data:
            return {"error": "Article not found"}
        
        # Collect metrics from all platforms
        performance_data = {
            "article_id": article_id,
            "title": article_data.get("metadata", {}).get("title", "Unknown"),
            "topic": article_data.get("metadata", {}).get("topic", "Unknown"),
            "generated_at": article_data.get("metadata", {}).get("platform_specific", {}).get("generated_at"),
            "strategy_used": article_data.get("metadata", {}).get("platform_specific", {}).get("original_strategy"),
            "platforms": {}
        }
        
        # Get metrics for each platform
        for result in article_data.get("publishing_results", []):
            platform = result.get("platform")
            if platform and result.get("success"):
                article_platform_id = result.get("article_id")
                if article_platform_id:
                    metrics = self.storage_manager.load_metrics(platform, article_platform_id)
                    if metrics:
                        performance_data["platforms"][platform] = metrics
        
        # Calculate aggregate metrics
        total_views = sum(m.get("views", 0) for m in performance_data["platforms"].values())
        total_reads = sum(m.get("reads", 0) for m in performance_data["platforms"].values())
        
        performance_data["aggregated"] = {
            "total_views": total_views,
            "total_reads": total_reads,
            "read_ratio": total_reads / total_views if total_views > 0 else 0,
            "engagement_score": self._calculate_engagement_score(performance_data["platforms"])
        }
        
        return performance_data
    
    def get_content_analytics(self, days: int = 30) -> Dict[str, Any]:
        """Get analytics for all content in the specified time period."""
        articles = self.storage_manager.list_articles()
        
        # Filter articles by date
        cutoff_date = datetime.now() - timedelta(days=days)
        recent_articles = []
        
        for article in articles:
            published_at = article.get("published_at")
            if published_at:
                try:
                    pub_date = datetime.fromtimestamp(published_at)
                    if pub_date >= cutoff_date:
                        recent_articles.append(article)
                except Exception:
                    # Skip articles with invalid dates
                    continue
        
        # Calculate analytics
        total_articles = len(recent_articles)
        total_views = 0
        total_reads = 0
        platforms_used = set()
        strategies_used = {}
        topics = {}
        
        for article in recent_articles:
            # Platform analytics
            for result in article.get("publishing_results", []):
                if result.get("success"):
                    platforms_used.add(result.get("platform"))
            
            # Strategy analytics
            strategy = article.get("metadata", {}).get("platform_specific", {}).get("original_strategy")
            if strategy:
                strategies_used[strategy] = strategies_used.get(strategy, 0) + 1
            
            # Topic analytics
            topic = article.get("metadata", {}).get("topic", "Unknown")
            topics[topic] = topics.get(topic, 0) + 1
            
            # Performance metrics
            for platform_data in article.get("platforms", {}).values():
                total_views += platform_data.get("views", 0)
                total_reads += platform_data.get("reads", 0)
        
        analytics = {
            "period_days": days,
            "total_articles": total_articles,
            "total_views": total_views,
            "total_reads": total_reads,
            "average_views_per_article": total_views / total_articles if total_articles > 0 else 0,
            "platforms_used": list(platforms_used),
            "strategy_distribution": strategies_used,
            "topic_distribution": topics,
            "engagement_rate": total_reads / total_views if total_views > 0 else 0
        }
        
        return analytics
    
    def _calculate_engagement_score(self, platform_metrics: Dict[str, Any]) -> float:
        """Calculate overall engagement score across platforms."""
        if not platform_metrics:
            return 0.0
        
        scores = []
        
        for metrics in platform_metrics.values():
            views = metrics.get("views", 0)
            reads = metrics.get("reads", 0)
            claps = metrics.get("claps", 0)
            
            if views > 0:
                # Weighted engagement calculation
                read_ratio = reads / views
                clap_ratio = claps / max(views, 1)
                
                # Normalize and weight components
                engagement = (read_ratio * 0.6 + clap_ratio * 0.4) * 100
                scores.append(min(engagement, 100))
        
        return sum(scores) / len(scores) if scores else 0.0
    
    def get_platform_comparison(self, days: int = 30) -> Dict[str, Any]:
        """Compare performance across platforms."""
        articles = self.storage_manager.list_articles()
        platform_stats = {}
        
        for article in articles:
            for result in article.get("publishing_results", []):
                platform = result.get("platform")
                if platform and result.get("success"):
                    if platform not in platform_stats:
                        platform_stats[platform] = {
                            "articles": 0,
                            "total_views": 0,
                            "total_reads": 0,
                            "total_claps": 0,
                            "article_ids": []
                        }
                    
                    platform_stats[platform]["articles"] += 1
                    platform_stats[platform]["article_ids"].append(result.get("article_id"))
        
        # Get detailed metrics for each platform
        for platform, stats in platform_stats.items():
            for article_id in stats["article_ids"]:
                metrics = self.storage_manager.load_metrics(platform, article_id)
                if metrics:
                    stats["total_views"] += metrics.get("views", 0)
                    stats["total_reads"] += metrics.get("reads", 0)
                    stats["total_claps"] += metrics.get("claps", 0)
            
            # Calculate averages
            article_count = stats["articles"]
            if article_count > 0:
                stats["avg_views"] = stats["total_views"] / article_count
                stats["avg_reads"] = stats["total_reads"] / article_count
                stats["avg_claps"] = stats["total_claps"] / article_count
                stats["read_ratio"] = stats["total_reads"] / stats["total_views"] if stats["total_views"] > 0 else 0
        
        return platform_stats
    
    def identify_top_performers(self, days: int = 30, limit: int = 10) -> List[Dict[str, Any]]:
        """Identify top performing articles."""
        articles = self.storage_manager.list_articles()
        performers = []
        
        for article in articles:
            content_id = article.get("metadata", {}).get("platform_specific", {}).get("content_id")
            if not content_id:
                continue
            
            # Get performance data
            performance = self.get_article_performance(content_id, days)
            if "error" in performance:
                continue
            
            aggregated = performance.get("aggregated", {})
            performers.append({
                "article_id": content_id,
                "title": performance["title"],
                "topic": performance["topic"],
                "total_views": aggregated.get("total_views", 0),
                "total_reads": aggregated.get("total_reads", 0),
                "engagement_score": aggregated.get("engagement_score", 0),
                "platforms": list(performance["platforms"].keys())
            })
        
        # Sort by engagement score
        performers.sort(key=lambda x: x["engagement_score"], reverse=True)
        
        return performers[:limit]