"""Content metadata enrichment module."""

import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)


class MetadataEnricher:
    """Enriches content metadata with additional information and optimization."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.enrichment_rules = self._load_enrichment_rules()
    
    def _load_enrichment_rules(self) -> Dict[str, Any]:
        """Load metadata enrichment rules."""
        try:
            rules_path = Path("config/enrichment_rules.json")
            if rules_path.exists():
                with open(rules_path, 'r') as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load enrichment rules: {e}")
        
        # Default enrichment rules
        return {
            "topic_mapping": {
                "technology": ["tech", "software", "innovation"],
                "programming": ["coding", "development", "software-engineering"],
                "business": ["entrepreneurship", "startup", "strategy", "leadership"],
                "productivity": ["efficiency", "time-management", "self-improvement", "habits"],
                "career": ["professional-development", "success", "leadership", "skills"],
                "finance": ["money", "investing", "wealth", "financial-planning"],
                "health": ["wellness", "fitness", "mental-health", "lifestyle"],
                "marketing": ["digital-marketing", "growth", "branding", "social-media"],
                "design": ["ux", "ui", "creative", "visual-design"],
                "data": ["analytics", "machine-learning", "ai", "statistics"]
            },
            "tag_recommendations": {
                "technology": ["trending", "innovation", "future"],
                "tutorial": ["how-to", "guide", "beginners"],
                "beginners": ["getting-started", "basics", "introduction"],
                "advanced": ["expert", "advanced", "technical"],
                "case-study": ["real-world", "examples", "implementation"]
            }
        }
    
    def enrich(self, content: object, params: object) -> object:
        """Enrich content metadata."""
        if not content.metadata:
            content.metadata = ContentMetadata()
        
        # Enrich tags
        self._enrich_tags(content.metadata, params)
        
        # Enrich topic mapping
        self._enrich_topic_mapping(content.metadata, params)
        
        # Add content insights
        self._add_content_insights(content.metadata, content)
        
        # Add publishing insights
        self._add_publishing_insights(content.metadata)
        
        return content
    
    def _enrich_tags(self, metadata: object, params: object) -> None:
        """Enrich and expand tags."""
        original_tags = set(metadata.tags) if metadata.tags else set()
        enriched_tags = original_tags.copy()
        
        # Add tags based on topic
        topic = params.topic or metadata.topic or ""
        topic_tags = self._get_topic_related_tags(topic)
        enriched_tags.update(topic_tags)
        
        # Add evergreen tags
        evergreen_tags = ["productivity", "learning", "growth", "success"]
        enriched_tags.update(evergreen_tags)
        
        # Add recommended tags based on content analysis
        recommended_tags = self._analyze_content_for_tags(metadata)
        enriched_tags.update(recommended_tags)
        
        # Add tags from keywords
        if params.keywords:
            keyword_tags = [kw.lower().replace(' ', '-') for kw in params.keywords]
            enriched_tags.update(keyword_tags)
        
        # Keep only unique, valid tags and limit quantity
        metadata.tags = self._cleanup_tags(list(enriched_tags))
    
    def _get_topic_related_tags(self, topic: str) -> set:
        """Get tags related to the topic."""
        related_tags = set()
        topic_lower = topic.lower()
        
        for topic_key, tags in self.enrichment_rules.get("topic_mapping", {}).items():
            if topic_key in topic_lower:
                related_tags.update(tags)
        
        return related_tags
    
    def _analyze_content_for_tags(self, metadata: object) -> set:
        """Analyze title and description for potential tags."""
        analyzed_tags = set()
        
        if metadata.title:
            # Extract important words from title
            words = re.findall(r'\b[a-z]{4,}\b', metadata.title.lower())
            analyzed_tags.update(words[:5])  # Take first 5 valid words
        
        # Add recommendation based on title patterns
        title_lower = metadata.title.lower() if metadata.title else ""
        
        for pattern_type, tags in self.enrichment_rules.get("tag_recommendations", {}).items():
            if pattern_type in title_lower:
                analyzed_tags.update(tags)
        
        return analyzed_tags
    
    def _cleanup_tags(self, tags: List[str]) -> List[str]:
        """Clean up and limit tag list."""
        # Remove duplicates, empty tags, very long tags
        cleaned = []
        seen = set()
        
        for tag in tags:
            tag = tag.lower().strip().replace(' ', '-')
            if tag and len(tag) < 30 and tag not in seen:
                cleaned.append(tag)
                seen.add(tag)
        
        # Limit to 5 most relevant tags
        return cleaned[:5]
    
    def _enrich_topic_mapping(self, metadata: object, params: object) -> None:
        """Enrich topic mapping and categorization."""
        topic = params.topic or metadata.topic
        if not topic:
            return
        
        # Map to known categories
        metadata.platform_specific = metadata.platform_specific or {}
        metadata.platform_specific["primary_category"] = self._categorize_topic(topic)
        metadata.platform_specific["confidence_score"] = self._calculate_topic_confidence(topic)
    
    def _categorize_topic(self, topic: str) -> str:
        """Categorize topic into known categories."""
        topic_lower = topic.lower()
        
        category_keywords = {
            "technology": ["tech", "software", "computer", "digital", "app", "platform"],
            "programming": ["code", "programming", "development", "developer", "api", "framework"],
            "business": ["business", "startup", "entrepreneur", "company", "industry"],
            "productivity": ["productivity", "efficiency", "habits", "routine", "workflow"],
            "career": ["career", "job", "work", "professional", "interview", "salary"]
        }
        
        for category, keywords in category_keywords.items():
            if any(keyword in topic_lower for keyword in keywords):
                return category
        
        # Default category
        return "general"
    
    def _calculate_topic_confidence(self, topic: str) -> float:
        """Calculate confidence in topic categorization."""
        # Simple confidence calculation based on keyword matches
        topic_lower = topic.lower()
        category_keywords = {
            "technology": ["tech", "software", "computer", "digital", "app"],
            "programming": ["code", "programming", "development", "developer"],
            "business": ["business", "startup", "entrepreneur", "company"],
            "productivity": ["productivity", "efficiency", "habits", "routine"],
            "career": ["career", "job", "work", "professional"]
        }
        
        max_matches = 0
        total_keywords = sum(len(keywords) for keywords in category_keywords.values())
        
        for category, keywords in category_keywords.items():
            matches = sum(1 for keyword in keywords if keyword in topic_lower)
            max_matches = max(max_matches, matches)
        
        return min(1.0, max_matches / 3)  # Normalize to 0-1 range
    
    def _add_content_insights(self, metadata: object, content: object) -> None:
        """Add insights based on content analysis."""
        if not metadata.platform_specific:
            metadata.platform_specific = {}
        
        # Estimate reading time
        word_count = len(content.content.split())
        reading_time = round(word_count / 200)  # Average reading speed
        
        metadata.platform_specific.update({
            "estimated_reading_time": reading_time,
            "word_count": word_count,
            "content_grade_level": self._estimate_grade_level(content.content)
        })
    
    def _estimate_grade_level(self, text: str) -> str:
        """Estimate content reading grade level."""
        # Simple estimation based on sentence length and word complexity
        sentences = text.split('.')
        words = text.split()
        
        if len(sentences) == 0 or len(words) == 0:
            return "unknown"
        
        avg_words_per_sentence = len(words) / len(sentences)
        avg_word_length = sum(len(word) for word in words) / len(words)
        
        if avg_words_per_sentence > 25 or avg_word_length > 7:
            return "college"
        elif avg_words_per_sentence > 20 or avg_word_length > 6:
            return "high_school"
        else:
            return "middle_school"
    
    def _add_publishing_insights(self, metadata: object) -> None:
        """Add publishing optimization insights."""
        if not metadata.platform_specific:
            metadata.platform_specific = {}
        
        # Best publishing times (general recommendations)
        best_times = {
            "monday": "10:00",
            "tuesday": "14:00", 
            "wednesday": "11:00",
            "thursday": "13:00",
            "friday": "12:00"
        }
        
        # Simple recommendation: Tuesday or Thursday early afternoon
        metadata.platform_specific["recommended_publish_time"] = best_times.get("tuesday")
        metadata.platform_specific["publish_day"] = "tuesday"
        
        # Add content freshness score
        metadata.platform_specific["freshness_score"] = self._calculate_freshness_score(metadata)
    
    def _calculate_freshness_score(self, metadata: object) -> float:
        """Calculate content freshness score (0.0 to 1.0)."""
        # For evergreen content, this could analyze topic trends
        # For now, return a default score based on category
        if hasattr(metadata, 'platform_specific') and metadata.platform_specific:
            category = metadata.platform_specific.get('primary_category', 'general')
            
            # Technology content tends to need higher freshness
            if category in ['technology', 'programming']:
                return 0.7
            # Evergreen content
            elif category in ['productivity', 'career']:
                return 0.9
        
        return 0.8  # Default freshness
