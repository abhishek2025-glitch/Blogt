"""Semantic similarity and embedding utilities for content deduplication."""

from typing import List, Optional, Union
from pathlib import Path
import logging
import hashlib

logger = logging.getLogger(__name__)

class EmbeddingManager:
    """Manages text embeddings for semantic similarity calculations."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None
        self._tokenizer = None
    
    def _load_model(self):
        """Lazy load the sentence transformer model."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self.model_name)
                logger.info(f"Loaded embedding model: {self.model_name}")
            except ImportError:
                logger.warning("sentence-transformers not available, using fallback similarity")
                self._model = None
            except Exception as e:
                logger.error(f"Failed to load embedding model: {e}")
                self._model = None
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate semantic similarity between two pieces of text."""
        if not text1 or not text2:
            return 0.0
        
        # Load model if not already loaded
        self._load_model()
        
        if self._model is None:
            # Fallback to simple similarity calculation
            return self._fallback_similarity(text1, text2)
        
        try:
            # Calculate embeddings
            embeddings = self._model.encode([text1, text2])
            
            # Calculate cosine similarity
            from sklearn.metrics.pairwise import cosine_similarity
            similarity_matrix = cosine_similarity(embeddings)
            
            return float(similarity_matrix[0][1])
            
        except Exception as e:
            logger.error(f"Similarity calculation failed: {e}")
            return self._fallback_similarity(text1, text2)
    
    def _fallback_similarity(self, text1: str, text2: str) -> float:
        """Fallback similarity calculation using simple measures."""
        # Simple overlap similarity
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        # Calculate Jaccard similarity
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        jaccard = intersection / union if union > 0 else 0
        
        # Boost score for longer overlap
        length_bonus = min(len(words1.intersection(words2)) / max(len(words1), len(words2)), 1.0)
        
        return (jaccard + length_bonus) / 2
    
    def calculate_batch_similarity(self, texts: List[str]) -> List[List[float]]:
        """Calculate pairwise similarities for a list of texts."""
        if len(texts) < 2:
            return []
        
        self._load_model()
        
        if self._model is None:
            # Fallback: calculate pairwise similarities using fallback method
            similarities = []
            for i, text1 in enumerate(texts):
                row = []
                for j, text2 in enumerate(texts):
                    if i == j:
                        row.append(1.0)
                    else:
                        row.append(self._fallback_similarity(text1, text2))
                similarities.append(row)
            return similarities
        
        try:
            embeddings = self._model.encode(texts)
            from sklearn.metrics.pairwise import cosine_similarity
            similarity_matrix = cosine_similarity(embeddings)
            
            return similarity_matrix.tolist()
            
        except Exception as e:
            logger.error(f"Batch similarity calculation failed: {e}")
            # Recursively try with fallback
            return self.calculate_batch_similarity(texts)
    
    def find_duplicates(self, texts: List[str], threshold: float = 0.85) -> List[tuple]:
        """Find duplicate pairs in a list of texts."""
        if len(texts) < 2:
            return []
        
        duplicates = []
        
        # Use batch calculation for better performance
        similarity_matrix = self.calculate_batch_similarity(texts)
        
        for i in range(len(texts)):
            for j in range(i + 1, len(texts)):
                similarity = similarity_matrix[i][j]
                if similarity >= threshold:
                    duplicates.append((i, j, similarity))
        
        return duplicates
    
    def get_content_fingerprint(self, text: str) -> Optional[str]:
        """Generate a content fingerprint for duplicate detection."""
        if not text:
            return None
        
        self._load_model()
        
        if self._model is None:
            # Fallback: use a hash of the content
            content_hash = hashlib.md5(text.encode()).hexdigest()[:16]
            return f"fallback_{content_hash}"
        
        try:
            # Get embedding and convert to fingerprint
            embedding = self._model.encode([text])[0]
            
            # Convert to binary representation
            import numpy as np
            binary_repr = np.packbits((embedding > embedding.mean()).astype(int))
            
            # Convert to hex string
            import binascii
            fingerprint = binascii.hexlify(binary_repr).decode()
            
            return fingerprint
            
        except Exception as e:
            logger.error(f"Fingerprint generation failed: {e}")
            return None
    
    def is_duplicate_content(self, text1: str, text2: str, threshold: float = 0.85) -> bool:
        """Check if two texts are duplicates."""
        similarity = self.calculate_similarity(text1, text2)
        return similarity >= threshold
    
    def deduplicate_content(self, texts: List[str], threshold: float = 0.85) -> List[str]:
        """Remove duplicate content from list, keeping first occurrences."""
        if len(texts) < 2:
            return texts
        
        duplicate_pairs = self.find_duplicates(texts, threshold)
        
        # Create set of indices to remove (keep the later duplicates)
        indices_to_remove = set()
        for i, j, _ in duplicate_pairs:
            indices_to_remove.add(j)  # Remove the later duplicate
        
        # Create deduplicated list
        deduplicated = [text for idx, text in enumerate(texts) if idx not in indices_to_remove]
        
        if len(deduplicated) < len(texts):
            logger.info(f"Removed {len(texts) - len(deduplicated)} duplicate items")
        
        return deduplicated