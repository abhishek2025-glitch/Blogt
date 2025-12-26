"""Content generation engine with multi-strategy support."""

import time
import uuid
from typing import Optional, List, Dict, Any, Tuple
import logging
from datetime import datetime

from .strategies import (
    BaseStrategy, LLMStrategy, TemplateStrategy, HybridStrategy,
    GeneratedContent, GenerationParams
)
from .optimizer import ContentOptimizer
from .metadata import MetadataEnricher
from ..shared.embeddings import EmbeddingManager
from ..shared.error_handler import ErrorHandler


logger = logging.getLogger(__name__)


class ContentGenerator:
    """Multi-strategy content generation engine."""
    
    def __init__(self, config: Dict[str, Any], llm_api_key: Optional[str] = None):
        self.config = config
        self.generation_config = config.get("generation", {})
        self.strategies: Dict[str, BaseStrategy] = {}
        self.embedding_manager = EmbeddingManager()
        self.error_handler = ErrorHandler()
        
        # Initialize strategies
        self._initialize_strategies(llm_api_key)
    
    def _initialize_strategies(self, llm_api_key: Optional[str]) -> None:
        """Initialize available generation strategies."""
        # Initialize LLM strategy if API key available
        if llm_api_key:
            self.strategies["llm"] = LLMStrategy(api_key=llm_api_key)
            self.strategies["hybrid"] = HybridStrategy(api_key=llm_api_key)
        
        # Always initialize template strategies
        self.strategies["template"] = TemplateStrategy()
        self.strategies["evergreen"] = self.strategies["template"]  # Alias
        
        # Set default strategy
        self.default_strategy = self.generation_config.get("default_strategy", "template")
        
        if self.default_strategy not in self.strategies:
            logger.warning(f"Default strategy {self.default_strategy} not available, using template")
            self.default_strategy = "template"
    
    def generate_content(
        self,
        topic: Optional[str] = None,
        strategy: Optional[str] = None,
        keywords: Optional[List[str]] = None,
        target_length: int = 1500,
        earnings_multiplier: float = 1.0
    ) -> Tuple[Optional[GeneratedContent], str]:
        """
        Generate content using the specified or fallback strategies.
        
        Returns:
            Tuple of (GeneratedContent, strategy_used)
        """
        params = GenerationParams()
        params.topic = topic
        params.keywords = keywords or []
        params.target_length = target_length
        params.earnings_multiplier = earnings_multiplier
        
        strategy = strategy or self.default_strategy
        strategies_to_try = self._get_strategy_chain(strategy)
        
        last_error: Optional[Exception] = None
        generated_content: Optional[GeneratedContent] = None
        strategy_used: str = "none"
        
        for attempt, strat_name in enumerate(strategies_to_try):
            if not strat_name or strat_name not in self.strategies:
                logger.warning(f"Strategy {strat_name} not available")
                continue
            
            strategy_obj = self.strategies[strat_name]
            
            # Check if strategy can handle this request
            if not strategy_obj.can_generate(params):
                logger.debug(f"Strategy {strat_name} cannot generate for topic: {topic}")
                continue
            
            try:
                logger.info(f"Attempting content generation with {strat_name} strategy")
                params.previous_attempts = attempt
                
                generated_content = strategy_obj.generate(params)
                
                if generated_content:
                    strategy_used = strat_name
                    self.logger.info(
                        f"Content generated successfully using {strat_name} "
                        f"(quality: {generated_content.quality_score:.2f}, "
                        f"time: {generated_content.generation_time:.2f}s)"
                    )
                    break
                    
            except Exception as e:
                logger.error(f"Strategy {strat_name} failed: {e}")
                last_error = e
                continue
        
        if not generated_content:
            error_msg = f"All generation strategies failed. Last error: {last_error}"
            logger.error(error_msg)
            self.error_handler.handle_error(error_msg)
            return None, "failed"
        
        # Optimize and enrich generated content
        optimized_content = self._optimize_content(generated_content, params)
        enriched_content = self._enrich_metadata(optimized_content, params)
        
        # Add content ID
        enriched_content.metadata.platform_specific = {
            "content_id": str(uuid.uuid4()),
            "generated_at": datetime.utcnow().isoformat(),
            "original_strategy": strategy_used,
            "attempts": params.previous_attempts + 1
        }
        
        return enriched_content, strategy_used
    
    def _get_strategy_chain(self, requested_strategy: str) -> List[str]:
        """Get ordered list of strategies to try."""
        fallback_strategies = self.generation_config.get("fallback_strategies", ["template"])
        
        # Start with requested strategy
        chain = [requested_strategy]
        
        # Add fallback strategies
        for fallback in fallback_strategies:
            if fallback not in chain:
                chain.append(fallback)
        
        # Always end with template as final fallback
        if "template" not in chain:
            chain.append("template")
        
        return chain
    
    def _optimize_content(self, content: GeneratedContent, params: GenerationParams) -> GeneratedContent:
        """Apply content optimization."""
        try:
            optimizer = ContentOptimizer(self.config)
            return optimizer.optimize(content, params)
        except Exception as e:
            logger.error(f"Content optimization failed: {e}")
            return content
    
    def _enrich_metadata(self, content: GeneratedContent, params: GenerationParams) -> GeneratedContent:
        """Enrich content metadata."""
        try:
            enricher = MetadataEnricher(self.config)
            return enricher.enrich(content, params)
        except Exception as e:
            logger.error(f"Metadata enrichment failed: {e}")
            return content
    
    def batch_generate(self, topics: List[str], **kwargs) -> List[Tuple[GeneratedContent, str]]:
        """Generate content for multiple topics."""
        results = []
        
        for topic in topics:
            try:
                content, strategy = self.generate_content(topic=topic, **kwargs)
                
                if content:
                    results.append((content, strategy))
                    # Rate limiting
                    time.sleep(1)
                else:
                    logger.warning(f"Failed to generate content for topic: {topic}")
                    
            except Exception as e:
                logger.error(f"Batch generation failed for topic '{topic}': {e}")
                continue
        
        return results
    
    def estimate_token_count(self, content: str) -> int:
        """Estimate the token count of content."""
        # Rough estimate: 1 token ≈ 0.75 words
        word_count = len(content.split())
        return int(word_count * 1.33)
    
    def get_available_strategies(self) -> List[str]:
        """Get list of available generation strategies."""
        return list(self.strategies.keys())
    
    def is_duplicate_content(self, content1: str, content2: str, threshold: float = 0.85) -> bool:
        """Check if two pieces of content are duplicates."""
        try:
            similarity = self.embedding_manager.calculate_similarity(content1, content2)
            return similarity >= threshold
        except Exception as e:
            logger.error(f"Duplicate content check failed: {e}")
            return False
    
    def generate_variations(self, base_content: GeneratedContent, num_variations: int = 3) -> List[GeneratedContent]:
        """Generate content variations using different strategies."""
        variations = []
        topic = base_content.metadata.topic
        
        available_strategies = self.get_available_strategies()
        available_strategies = [s for s in available_strategies if s != "evergreen"]  # Avoid duplicates
        
        for i in range(min(num_variations, len(available_strategies))):
            strategy = available_strategies[i]
            
            try:
                new_content, used_strategy = self.generate_content(
                    topic=topic,
                    strategy=strategy
                )
                
                if new_content:
                    # Ensure content is different enough
                    if not self.is_duplicate_content(
                        base_content.content,
                        new_content.content,
                        threshold=0.8
                    ):
                        variations.append(new_content)
                        
            except Exception as e:
                logger.error(f"Failed to generate variation {i+1}: {e}")
                continue
        
        return variations