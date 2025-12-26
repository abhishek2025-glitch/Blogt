"""Template-based content generation strategy."""

import random
import time
from typing import Optional, Dict, Any
from pathlib import Path
import json
import logging

from .base_strategy import BaseStrategy, GeneratedContent, GenerationParams, ContentMetadata


logger = logging.getLogger(__name__)


class TemplateStrategy(BaseStrategy):
    """Template-based content generation strategy for fallback."""
    
    def __init__(self):
        super().__init__("template")
        self.templates: Dict[str, Any] = {}
        self.evergreen_topics = [
            "productivity", "learning", "technology", "career", "health",
            "finance", "relationships", "creativity", "mindfulness", "goals"
        ]
        self._load_templates()
    
    def _load_templates(self) -> None:
        """Load content templates from configuration."""
        try:
            # Load from config/templates.json
            template_path = Path("config/templates.json")
            if template_path.exists():
                with open(template_path, 'r') as f:
                    self.templates = json.load(f)
            else:
                # Use default templates
                self.templates = self._get_default_templates()
        except Exception as e:
            logger.error(f"Failed to load templates: {e}")
            self.templates = self._get_default_templates()
    
    def _get_default_templates(self) -> Dict[str, Any]:
        """Get default templates if config file doesn't exist."""
        return {
            "article_template": {
                "title": "{topic}: A Comprehensive Guide",
                "structure": [
                    "introduction",
                    "background", 
                    "key_concepts",
                    "practical_applications",
                    "common_challenges",
                    "best_practices",
                    "future_outlook",
                    "conclusion"
                ],
                "word_count": 1200
            },
            "tutorial_template": {
                "title": "How to Master {topic} in 2024",
                "structure": [
                    "what_youll_learn",
                    "prerequisites", 
                    "step_by_step_guide",
                    "examples",
                    "troubleshooting",
                    "next_steps"
                ],
                "word_count": 1000
            },
            "explainer_template": {
                "title": "What is {topic}? Everything You Need to Know",
                "structure": [
                    "what_is_it",
                    "why_it_matters",
                    "how_it_works",
                    "real_world_examples", 
                    "benefits_and_drawbacks",
                    "getting_started",
                    "conclusion"
                ],
                "word_count": 800
            }
        }
    
    def can_generate(self, params: GenerationParams) -> bool:
        """Template strategy can always generate content."""
        return True
    
    def generate(self, params: GenerationParams) -> Optional[GeneratedContent]:
        """Generate content using templates."""
        start_time = time.time()
        
        try:
            # Select appropriate template
            template = self._select_template(params)
            
            # Determine topic
            topic = self._get_topic(params)
            
            # Generate content from template
            content = self._fill_template(template, topic, params)
            
            # Create metadata
            metadata = self._create_metadata(template, topic)
            
            # Calculate generation time
            generation_time = time.time() - start_time
            
            # Create result
            result = GeneratedContent(
                content=content,
                metadata=metadata
            )
            result.generation_time = generation_time
            result.strategy_used = "template"
            result.quality_score = self._calculate_quality_score(result)
            
            # Validate generated content
            if self.validate_content(result):
                return result
            else:
                logger.warning("Generated template content failed validation")
                return None
                
        except Exception as e:
            logger.error(f"Template generation failed: {e}")
            return None
    
    def _select_template(self, params: GenerationParams) -> Dict[str, Any]:
        """Select appropriate template based on topic and requirements."""
        if not self.templates:
            raise ValueError("No templates loaded")
        
        # Choose based on topic keywords
        topic_lower = (params.topic or "").lower()
        
        if "tutorial" in topic_lower or "how to" in topic_lower:
            return self.templates.get("tutorial_template", self.templates["article_template"])
        elif "what is" in topic_lower or "explained" in topic_lower:
            return self.templates.get("explainer_template", self.templates["article_template"])
        else:
            # Default to article template
            return self.templates.get("article_template", list(self.templates.values())[0])
    
    def _get_topic(self, params: GenerationParams) -> str:
        """Extract or determine the topic."""
        if params.topic:
            return params.topic
        
        # Choose a random evergreen topic if none provided
        return random.choice(self.evergreen_topics)
    
    def _fill_template(self, template: Dict[str, Any], topic: str, params: GenerationParams) -> str:
        """Fill template with actual content."""
        title = template["title"].format(topic=topic.title())
        
        sections = []
        sections.append(f"# {title}\n\n")
        
        # Generate content for each section
        for section_key in template["structure"]:
            section_content = self._generate_section(section_key, topic, params)
            sections.append(section_content)
        
        content = "\n\n".join(sections)
        
        # Ensure minimum length
        if len(content.split()) < 300:
            content += self._generate_expansion(topic, params)
        
        return content
    
    def _generate_section(self, section_key: str, topic: str, params: GenerationParams) -> str:
        """Generate content for a specific section."""
        template_texts = {
            "introduction": f"In this article, we'll explore {topic} in depth. Whether you're new to this concept or looking to deepen your understanding, this comprehensive guide will provide valuable insights and practical knowledge.",
            "background": f"The concept of {topic} has evolved significantly over time. Understanding its origins and development helps provide context for current applications and future possibilities.",
            "key_concepts": f"At its core, {topic} involves several key principles and concepts. Understanding these fundamental elements is crucial for practical application and deeper comprehension.",
            "practical_applications": f"{topic.title()} has numerous practical applications across various fields. Real-world implementations demonstrate its value and versatility.",
            "common_challenges": f"While working with {topic}, several common challenges often arise. Understanding these potential obstacles and their solutions can significantly improve outcomes.",
            "best_practices": f"Based on industry experience and expert recommendations, following best practices when working with {topic} can lead to better results and more efficient processes.",
            "future_outlook": f"The future of {topic} looks promising, with emerging trends and technologies opening up new possibilities and applications.",
            "conclusion": f"{topic.title()} represents a significant area of opportunity and growth. By understanding its principles and applications, you can leverage its potential for your own goals and objectives.",
            "what_youll_learn": f"By the end of this guide, you will understand the fundamentals of {topic} and be able to apply this knowledge in practical scenarios.",
            "prerequisites": f"Before diving into {topic}, it's helpful to have basic familiarity with related concepts and tools. ",
            "step_by_step_guide": f"Follow these steps to work effectively with {topic}. This systematic approach will help you achieve better results.",
            "examples": f"Here are some concrete examples of {topic} in action. These real-world scenarios will help solidify your understanding.",
            "troubleshooting": f"Common issues when working with {topic} include setup problems, configuration errors, and implementation challenges.",
            "next_steps": f"After mastering the basics of {topic}, consider exploring advanced techniques, contributing to the community, or applying your knowledge to solve real problems.",
            "what_is_it": f"{topic.title()} refers to [specific definition and explanation of the concept]. Understanding what it is forms the foundation for all further learning.",
            "why_it_matters": f"In today's [relevant context], {topic} plays a crucial role. Understanding its importance helps explain why so many people and organizations invest time and resources in this area.",
            "how_it_works": f"The mechanics of {topic} involve [core processes and principles]. Understanding these underlying mechanisms provides deeper insight into its functionality.",
            "real_world_examples": f"Examples of {topic} can be found in [relevant industries and applications]. These practical implementations demonstrate its real-world impact.",
            "benefits_and_drawbacks": f"Like any [category of thing], {topic} has both advantages and disadvantages. Understanding both sides helps make informed decisions about its use.",
            "getting_started": f"If you're ready to start working with {topic}, here are the initial steps to take. This practical approach will help you begin your journey.",
        }
        
        content = template_texts.get(section_key, f"This section covers important aspects of {topic}.")
        
        # Add sections headers
        section_titles = {
            "introduction": "## Introduction\n\n",
            "background": "## Background and History\n\n",
            "key_concepts": "## Key Concepts\n\n",
            "practical_applications": "## Practical Applications\n\n",
            "common_challenges": "## Common Challenges and Solutions\n\n",
            "best_practices": "## Best Practices\n\n",
            "future_outlook": "## Future Outlook\n\n",
            "conclusion": "## Conclusion\n\n",
            "what_youll_learn": "## What You'll Learn\n\n",
            "prerequisites": "## Prerequisites\n\n",
            "step_by_step_guide": "## Step-by-Step Guide\n\n",
            "examples": "## Examples and Use Cases\n\n",
            "troubleshooting": "## Troubleshooting\n\n",
            "next_steps": "## Next Steps\n\n",
            "what_is_it": "## What is {topic}?\n\n",
            "why_it_matters": "## Why It Matters\n\n",
            "how_it_works": "## How It Works\n\n",
            "real_world_examples": "## Real-World Examples\n\n",
            "benefits_and_drawbacks": "## Benefits and Drawbacks\n\n",
            "getting_started": "## Getting Started\n\n",
        }
        
        title = section_titles.get(section_key, f"## {section_key.replace('_', ' ').title()}\n\n")
        return title + content
    
    def _create_metadata(self, template: Dict[str, Any], topic: str) -> ContentMetadata:
        """Create metadata for generated content."""
        metadata = ContentMetadata()
        metadata.title = template["title"].format(topic=topic.title())
        metadata.description = f"A comprehensive guide to {topic.title()} with practical insights and actionable advice."
        metadata.topic = topic
        
        # Generate tags
        topic_lower = topic.lower()
        metadata.tags = [
            topic_lower,
            "guide", 
            "tutorial", 
            "best-practices"
        ]
        
        # Add some topic-specific tags
        if "productivity" in topic_lower:
            metadata.tags.extend(["efficiency", "time-management"])
        elif "technology" in topic_lower:
            metadata.tags.extend(["tech", "innovation"])
        elif "career" in topic_lower:
            metadata.tags.extend(["professional-development", "success"])
        
        return metadata
    
    def _calculate_quality_score(self, content: GeneratedContent) -> float:
        """Calculate a basic quality score for generated content."""
        score = 0.6  # Base score for template content
        
        # Bonus for content length
        word_count = len(content.content.split())
        if word_count >= 800:
            score += 0.2
        elif word_count >= 500:
            score += 0.1
        
        # Bonus for metadata completeness
        if content.metadata.title and len(content.metadata.title) > 10:
            score += 0.1
        if content.metadata.tags and len(content.metadata.tags) >= 3:
            score += 0.1
        
        return min(score, 1.0)
    
    def _generate_expansion(self, topic: str, params: GenerationParams) -> str:
        """Generate additional content to meet minimum length requirements."""
        return f"\n\n## Additional Insights on {topic.title()}\n\nThis section provides additional perspectives and insights on {topic}. As you continue to explore this topic, remember that practical experience combined with theoretical knowledge creates the best learning outcomes."


class EvergreenStrategy(TemplateStrategy):
    """Evergreen content strategy that focuses on timeless topics."""
    
    def __init__(self):
        super().__init__()
        self.name = "evergreen"
        self.evergreen_topics = [
            "productivity", "learning strategies", "technology fundamentals", 
            "career development", "health and wellness", "financial planning",
            "relationship building", "creative thinking", "mindfulness", "goal setting",
            "communication skills", "problem solving", "time management", "stress management",
            "work-life balance", "leadership skills", "critical thinking", "emotional intelligence"
        ]
    
    def can_generate(self, params: GenerationParams) -> bool:
        """Evergreen strategy prefers evergreen topics."""
        if not params.topic:
            return True
        
        topic_lower = params.topic.lower()
        return any(evergreen in topic_lower for evergreen in [
            "productivity", "learning", "technology", "career", "health",
            "finance", "relationship", "creative", "mindfulness", "goal"
        ])
    
    def _get_topic(self, params: GenerationParams) -> str:
        """Override to prefer evergreen topics."""
        if params.topic and self.can_generate(params):
            return params.topic
        
        # Choose a random evergreen topic
        return random.choice(self.evergreen_topics)