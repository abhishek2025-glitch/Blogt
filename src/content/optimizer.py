"""Content optimizer for SEO and earnings maximization."""

import re
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ContentOptimizer:
    """Optimizes generated content for SEO and earnings."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.earnings_multipliers = self._load_earnings_multipliers()
        self.earnings_config = config.get("earnings", {})
    
    def _load_earnings_multipliers(self) -> Dict[str, float]:
        """Load earnings multipliers from configuration."""
        try:
            earnings_path = "config/earnings_multipliers.json"
            with open(earnings_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Could not load earnings multipliers: {e}")
            # Default multipliers
            return {
                "default": 1.0,
                "technology": 1.5,
                "programming": 1.8,
                "business": 1.4,
                "finance": 2.0,
                "startup": 1.6,
                "productivity": 1.2,
                "career": 1.3,
                "health": 1.1,
                "design": 1.4,
                "marketing": 1.5,
                "blockchain": 2.2,
                "ai": 2.0,
                "data_science": 1.9,
                "cloud": 1.7
            }
    
    def optimize(self, content: object, params: object) -> object:
        """Main optimization entry point."""
        # Optimize title
        self._optimize_title(content.metadata, params)
        
        # Optimize content body
        self._optimize_content_body(content, params)
        
        # Optimize metadata
        self._optimize_metadata(content.metadata, params)
        
        # Calculate optimizations
        self._apply_earnings_multipliers(content.metadata, params)
        
        return content
    
    def _optimize_title(self, metadata: object, params: object) -> None:
        """Optimize title for maximum engagement and SEO."""
        title = metadata.title
        
        if not title:
            return
        
        # Apply earnings-based optimization
        title = self._apply_title_optimizations(title, metadata)
        
        # Ensure proper formatting
        if "#" not in title and title.isupper():
            title = title.title()  # Convert ALL CAPS to Title Case
        
        # Add numbered list formatting if applicable
        if any(word in title.lower() for word in ["ways", "tips", "steps", "reasons"]):
            title = self._add_number_to_title(title)
        
        # Add current year for relevancy
        current_year = datetime.now().year
        year_patterns = [r'\b202[0-9]\b', r'\b20[0-9]{2}\b']
        
        if not any(re.search(pattern, title) for pattern in year_patterns):
            # Add year if it makes sense
            if len(title) < 50:
                title += f" ({current_year})"
        
        metadata.title = title
    
    def _optimize_content_body(self, content: object, params: object) -> None:
        """Optimize content body for engagement and earnings."""
        content_text = content.content
        
        # Add engagement elements
        content_text = self._add_engagement_elements(content_text, params)
        
        # Ensure proper heading structure
        content_text = self._optimize_headings(content_text)
        
        # Optimize for reading time
        content_text = self._optimize_reading_experience(content_text)
        
        # Add relevant keywords naturally
        content_text = self._naturally_insert_keywords(content_text, params)
        
        content.content = content_text
    
    def _optimize_metadata(self, metadata: object, params: object) -> None:
        """Optimize metadata for better discoverability."""
        # Ensure tags are lowercase and relevant
        if metadata.tags:
            metadata.tags = [tag.lower().strip() for tag in metadata.tags]
        
        # Add earnings-optimized tags
        metadata.tags = self._add_optimized_tags(metadata.tags, params)
        
        # Optimize description
        if metadata.description:
            metadata.description = self._optimize_description(metadata.description, params)
    
    def _apply_earnings_multipliers(self, metadata: object, params: object) -> None:
        """Apply earnings multipliers based on topic and optimizations."""
        topic = params.topic or ""
        base_multiplier = params.earnings_multiplier
        
        # Find topic-specific multiplier
        topic_multiplier = self._get_topic_multiplier(topic)
        
        # Apply content quality multiplier
        content_multiplier = self._calculate_content_quality_multiplier(metadata)
        
        # Apply formatting multiplier
        formatting_multiplier = self._calculate_formatting_multiplier(metadata)
        
        # Calculate final multiplier
        metadata.earnings_multiplier = (
            base_multiplier *
            topic_multiplier *
            content_multiplier *
            formatting_multiplier
        )
    
    def _get_topic_multiplier(self, topic: str) -> float:
        """Get earnings multiplier for a specific topic."""
        if not topic:
            return 1.0
        
        topic_lower = topic.lower().replace(" ", "_")
        
        # Check for exact match
        if topic_lower in self.earnings_multipliers:
            return self.earnings_multipliers[topic_lower]
        
        # Check for partial matches
        for key, multiplier in self.earnings_multipliers.items():
            if key in topic_lower or topic_lower in key:
                return multiplier
        
        return self.earnings_multipliers.get("default", 1.0)
    
    def _apply_title_optimizations(self, title: str, metadata: object) -> str:
        """Apply earnings-focused optimizations to title."""
        optimized_title = title
        
        # Power words that increase engagement
        power_words = [
            "ultimate", "essential", "complete", "proven", "powerful",
            "guaranteed", "secret", "exclusive", "advanced", "revolutionary",
            "insane", "unbelievable", "jaw-dropping", "shocking", "incredible"
        ]
        
        # Add power words if not already present
        if not any(word in optimized_title.lower() for word in power_words):
            if len(optimized_title) < 40:
                optimized_title = f"The Ultimate Guide to {optimized_title}"
        
        # Ensure title length is optimal (50-60 characters ideal)
        if len(optimized_title) > 80:
            optimized_title = optimized_title[:77] + "..."
        
        return optimized_title
    
    def _add_number_to_title(self, title: str) -> str:
        """Add numbered format to title if applicable."""
        number_words = {
            "ways": 7, "tips": 10, "steps": 5, "reasons": 5,
            "secrets": 7, "strategies": 8, "hacks": 12, "ideas": 15
        }
        
        for word, num in number_words.items():
            if word in title.lower():
                # Check if number already exists
                if not re.search(r'\d+', title):
                    return f"{num} {title}"
        
        return title
    
    def _add_engagement_elements(self, content: str, params: object) -> str:
        """Add engagement elements to improve reader retention."""
        # Add hook at the beginning if not present
        if not content.strip().startswith("#"):
            lines = content.split('\n')
            intro_line = lines[0] if lines else ""
            
            # Check if we need a better hook
            if len(intro_line) < 100 or not any(word in intro_line.lower() for word in ["you", "your", "learn", "discover"]):
                hook = self._generate_hook(params.topic)
                content = f"{hook}\n\n{content}"
        
        # Add conclusion with call-to-action if not present
        if "conclusion" not in content.lower() and "concluding" not in content.lower():
            conclusion = self._generate_conclusion(params.topic)
            content += f"\n\n{conclusion}"
        
        return content
    
    def _generate_hook(self, topic: Optional[str]) -> str:
        """Generate an engaging hook for the content."""
        topic = topic or "this subject"
        hooks = [
            f"Imagine transforming your entire approach to {topic} in just one article.",
            f"What if everything you thought you knew about {topic} was just the beginning?",
            f"I've spent months researching {topic}, and what I discovered will surprise you.",
            f"Whether you're a complete beginner or an experienced pro, {topic} has something new to offer you.",
            f"The way we approach {topic} is fundamentally changing, and you need to know why."
        ]
        
        return random.choice(hooks) if hasattr(__import__('random'), 'choice') else hooks[0]
    
    def _generate_conclusion(self, topic: Optional[str]) -> str:
        """Generate conclusion with call-to-action."""
        topic = topic or "this subject"
        return f"## Conclusion\n\n{topic.title()} represents a significant opportunity for growth and improvement in your personal and professional life. By applying the insights and strategies shared in this guide, you can achieve better results and unlock new possibilities.\n\n**What step will you take today to put this knowledge into action?**"
    
    def _optimize_headings(self, content: str) -> str:
        """Ensure proper heading hierarchy and structure."""
        lines = content.split('\n')
        optimized_lines = []
        
        for line in lines:
            # Skip empty lines
            if not line.strip():
                optimized_lines.append(line)
                continue
            
            # Check if line looks like a heading without markdown
            if (len(line.strip()) < 80 and 
                not line.strip().startswith('#') and 
                not any(marker in line for marker in ['*', '_', '[', ']'])):
                
                # Convert to heading based on position and length
                if len(optimized_lines) < 3:  # Early in content
                    optimized_lines.append(f"## {line}")
                else:
                    optimized_lines.append(f"### {line}")
            else:
                optimized_lines.append(line)
        
        return '\n'.join(optimized_lines)
    
    def _optimize_reading_experience(self, content: str) -> str:
        """Optimize content for better reading experience."""
        # Add spacing between sections
        content = re.sub(r'(^### .+?$)', r'\n\n\1', content, flags=re.MULTILINE)
        
        # Ensure paragraphs are not too long
        lines = content.split('\n')
        optimized_lines = []
        
        for line in lines:
            words = line.split()
            if len(words) > 40 and not line.startswith('#') and not line.startswith('>'):
                # Break long sentences
                mid = len(words) // 2
                optimized_lines.append(' '.join(words[:mid]))
                optimized_lines.append(' '.join(words[mid:]))
            else:
                optimized_lines.append(line)
        
        return '\n'.join(optimized_lines)
    
    def _naturally_insert_keywords(self, content: str, params: object) -> str:
        """Insert keywords naturally throughout the content."""
        if not params.keywords:
            return content
        
        topic = params.topic or ""
        keywords = params.keywords.copy()
        
        # Remove topic from keywords to avoid duplication
        if topic.lower() in [kw.lower() for kw in keywords]:
            keywords = [kw for kw in keywords if kw.lower() != topic.lower()]
        
        # Insert keywords in strategic locations
        lines = content.split('\n')
        keyword_index = 0
        
        for i, line in enumerate(lines):
            # Insert keyword in some paragraphs
            if (not line.startswith('#') and len(line.strip()) > 50 and 
                keyword_index < len(keywords)):
                
                keyword = keywords[keyword_index]
                if keyword.lower() not in line.lower():
                    # Insert keyword naturally
                    words = line.split()
                    if len(words) > 5:
                        words.insert(3, keyword)
                        lines[i] = ' '.join(words)
                        keyword_index = (keyword_index + 1) % len(keywords)
        
        return '\n'.join(lines)
    
    def _add_optimized_tags(self, tags: List[str], params: object) -> List[str]:
        """Add optimized tags for better discoverability."""
        topic = params.topic or ""
        all_tags = set(tags)
        
        # Add high-performing tags based on topic
        high_performing_tags = {
            "technology": ["tech", "innovation", "software"],
            "programming": ["coding", "development", "tutorial"],
            "business": ["entrepreneurship", "startup", "strategy"],
            "productivity": ["efficiency", "time-management", "self-improvement"],
            "career": ["professional-development", "success", "leadership"]
        }
        
        # Add relevant high-performing tags
        for key, tag_list in high_performing_tags.items():
            if key in topic.lower():
                all_tags.update(tag_list)
        
        # Always include some evergreen tags
        evergreen_tags = ["productivity", "learning", "growth"]
        all_tags.update(evergreen_tags)
        
        # Limit to 5 most relevant tags
        return list(all_tags)[:5]
    
    def _optimize_description(self, description: str, params: object) -> str:
        """Optimize meta description for search engines."""
        if len(description) > 160:
            # Truncate but keep it meaningful
            words = description[:157].split()
            if len(words) > 10:
                description = ' '.join(words[:-1]) + "..."
        elif len(description) < 100:
            # Expand description
            topic = params.topic or "this subject"
            description += f" Learn everything you need to know about {topic} in this comprehensive guide."
        
        return description.strip()
    
    def _calculate_content_quality_multiplier(self, metadata: object) -> float:
        """Calculate multiplier based on content quality signals."""
        multiplier = 1.0
        
        # Title length bonus
        if len(metadata.title) >= 40 and len(metadata.title) <= 60:
            multiplier *= 1.1
        
        # Tag optimization bonus
        if len(metadata.tags) >= 3 and len(metadata.tags) <= 5:
            multiplier *= 1.05
        
        # Description optimization bonus
        if hasattr(metadata, 'description') and len(metadata.description) >= 120:
            multiplier *= 1.05
        
        return multiplier
    
    def _calculate_formatting_multiplier(self, metadata: object) -> float:
        """Calculate multiplier based on content formatting."""
        # This would analyze the actual content structure
        # For now, return a baseline multiplier
        return 1.0