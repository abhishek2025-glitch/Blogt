"""LLM-powered content generation strategy using OpenRouter API."""

import json
import time
import logging
from typing import Optional, Dict, Any
import requests
from pathlib import Path

from .base_strategy import BaseStrategy, GeneratedContent, GenerationParams, ContentMetadata
from ...shared.http_client import HttpClient


logger = logging.getLogger(__name__)


class LLMStrategy(BaseStrategy):
    """LLM-powered content generation strategy."""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__("llm")
        self.api_key = api_key or self._load_api_key()
        self.base_url = "https://openrouter.ai/api/v1"
        self.http_client = HttpClient()
        self.model = "anthropic/claude-3-sonnet-20240229"
        self.max_tokens = 4000
        self.temperature = 0.7
        
    def _load_api_key(self) -> Optional[str]:
        """Load OpenRouter API key from environment."""
        import os
        return os.environ.get("OPENROUTER_API_KEY")
    
    def can_generate(self, params: GenerationParams) -> bool:
        """Check if LLM can generate content."""
        if not self.api_key:
            self.logger.warning("No OpenRouter API key configured")
            return False
        
        # LLM can generate for any topic if it has an API key
        return True
    
    def generate(self, params: GenerationParams) -> Optional[GeneratedContent]:
        """Generate content using LLM."""
        start_time = time.time()
        
        if not self.api_key:
            self.logger.error("OpenRouter API key not configured")
            return None
        
        try:
            # Build prompt based on parameters
            prompt = self._build_prompt(params)
            
            # Call LLM API
            response = self._call_llm(prompt)
            
            if not response:
                return None
            
            # Parse and structure the response
            content_data = self._parse_response(response)
            
            if not content_data:
                return None
            
            # Create metadata
            metadata = self._create_metadata(params, content_data)
            
            # Calculate generation time
            generation_time = time.time() - start_time
            
            # Create result
            result = GeneratedContent(
                content=content_data["content"],
                metadata=metadata
            )
            result.generation_time = generation_time
            result.strategy_used = "llm"
            result.quality_score = content_data.get("quality_score", 0.7)
            
            # Validate generated content
            if self.validate_content(result):
                return result
            else:
                self.logger.warning("Generated LLM content failed validation")
                return None
                
        except Exception as e:
            self.logger.error(f"LLM generation failed: {e}")
            return None
    
    def _build_prompt(self, params: GenerationParams) -> str:
        """Build structured prompt for the LLM."""
        topic = params.topic or "general topic"
        keywords = ", ".join(params.keywords) if params.keywords else "engaging, informative"
        target_length = params.target_length
        
        prompt = f"""You are an expert content creator for Medium and other publishing platforms. 
Generate a high-quality, earnings-optimized article about {topic}.

REQUIREMENTS:
- Topic: {topic}
- Target word count: {target_length}
- Keywords to include: {keywords}
- Format: Markdown with proper headings and structure
- Style: Engaging, informative, reader-friendly
- Include: Title, meta description, tags

Please generate content following this structure:

1. **Title**: Create an engaging, SEO-optimized title (50-60 characters)
2. **Meta Description**: Compelling 2-3 sentence description for search engines
3. **Tags**: List 3-5 relevant tags in lowercase
4. **Content**: Well-structured article with proper markdown formatting
5. **Quality Score**: Assign a score 0.0-1.0 based on completeness and optimization

Focus on:
- Hook readers in the first paragraph
- Use data, examples, and actionable insights
- Optimize for engagement and reading time
- Include relevant subheadings for readability
- End with a strong call-to-action

Return your response in JSON format:
{{"title": "...", "description": "...", "tags": [...], "content": "...", "quality_score": 0.9}}
"""
        
        return prompt
    
    def _call_llm(self, prompt: str) -> Optional[str]:
        """Call OpenRouter API with retry logic."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://blogt.com",
            "X-Title": "Blogt Content Generator"
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": self.max_tokens,
            "temperature": self.temperature
        }
        
        try:
            response = self.http_client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                self.logger.error(f"LLM API error: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            self.logger.error(f"Failed to call LLM API: {e}")
            return None
    
    def _parse_response(self, response: str) -> Optional[Dict[str, Any]]:
        """Parse LLM response and extract content."""
        try:
            # Try to parse as JSON first
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            elif response.startswith("```"):
                response = response[3:]
            
            if response.endswith("```"):
                response = response[:-3]
            
            # Clean and parse
            response_data = json.loads(response.strip())
            
            if "content" not in response_data or "title" not in response_data:
                self.logger.warning("LLM response missing required fields")
                return None
            
            # Parse tags if they're a string
            tags = response_data.get("tags", [])
            if isinstance(tags, str):
                tags = [tag.strip() for tag in tags.split(",")]
            
            return {
                "title": response_data["title"],
                "description": response_data.get("description", ""),
                "tags": tags,
                "content": response_data["content"],
                "quality_score": response_data.get("quality_score", 0.8)
            }
            
        except json.JSONDecodeError:
            self.logger.error("Failed to parse LLM response as JSON")
            return None
        except Exception as e:
            self.logger.error(f"Error parsing LLM response: {e}")
            return None
    
    def _create_metadata(self, params: GenerationParams, content_data: Dict[str, Any]) -> ContentMetadata:
        """Create metadata from content data."""
        metadata = ContentMetadata()
        metadata.title = content_data["title"]
        metadata.description = content_data.get("description", "")
        metadata.tags = content_data.get("tags", [])
        metadata.topic = params.topic
        metadata.earnings_multiplier = params.earnings_multiplier
        
        return metadata


class HybridStrategy(LLMStrategy):
    """Hybrid strategy that combines LLM with template fallbacks."""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(api_key)
        from .template_strategy import TemplateStrategy
        self.template_strategy = TemplateStrategy()
        self.name = "hybrid"
    
    def can_generate(self, params: GenerationParams) -> bool:
        """Always can generate (uses template fallback)."""
        return True
    
    def generate(self, params: GenerationParams) -> Optional[GeneratedContent]:
        """Try LLM first, fall back to template if needed."""
        # Try LLM generation with retry
        max_llm_attempts = max(1, params.previous_attempts // 2)
        
        for attempt in range(max_llm_attempts):
            if attempt > 0:
                params.previous_attempts = attempt
            
            try:
                result = super().generate(params)
                if result and result.quality_score >= 0.7:
                    self.logger.info("LLM generation successful")
                    return result
            except Exception as e:
                self.logger.warning(f"LLM attempt {attempt + 1} failed: {e}")
        
        # Fall back to template strategy
        self.logger.info("Falling back to template strategy")
        return self.template_strategy.generate(params)