"""Retry handling with exponential backoff."""

import time
import logging
from typing import Callable, Any, Optional
from functools import wraps
from dataclasses import dataclass
from .error_handler import ErrorHandler

logger = logging.getLogger(__name__)

@dataclass
class RetryConfig:
    """Configuration for retry behavior."""
    max_attempts: int = 3
    initial_wait: float = 1.0
    max_wait: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    exceptions: tuple = (Exception,)
    success_callback: Optional[Callable] = None
    failure_callback: Optional[Callable] = None

class RetryHandler:
    """Handles retry logic with exponential backoff and jitter."""
    
    def __init__(self, config: Optional[RetryConfig] = None):
        self.config = config or RetryConfig()
        self.error_handler = ErrorHandler()
    
    def retry(self, operation_name: str = "operation"):
        """Decorator for retry logic."""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                result = self.execute_with_retry(func, operation_name, *args, **kwargs)
                return result
            return wrapper
        return decorator
    
    def execute_with_retry(self, func: Callable, operation_name: str, *args, **kwargs):
        """Execute a function with retry logic."""
        last_exception = None
        
        for attempt in range(1, self.config.max_attempts + 1):
            try:
                # Log attempt
                if attempt > 1:
                    logger.info(f"Retrying {operation_name}, attempt {attempt}/{self.config.max_attempts}")
                
                # Execute operation
                result = func(*args, **kwargs)
                
                # Success - call success callback if provided
                if self.config.success_callback:
                    self.config.success_callback(attempt, result)
                
                return result
                
            except Exception as e:
                last_exception = e
                
                # Check if we should retry
                if attempt >= self.config.max_attempts:
                    break
                
                if not isinstance(e, self.config.exceptions):
                    logger.error(f"Non-retryable error in {operation_name}: {e}")
                    break
                
                # Calculate wait time
                wait_time = self._calculate_wait_time(attempt)
                
                # Log retry attempt
                logger.warning(
                    f"{operation_name} failed: {e}, "
                    f"retrying in {wait_time:.1f}s (attempt {attempt + 1})"
                )
                
                # Handle error with context
                self.error_handler.handle_error(
                    e,
                    operation=operation_name,
                    context={
                        "attempt": attempt,
                        "max_attempts": self.config.max_attempts
                    }
                )
                
                # Wait before retry
                time.sleep(wait_time)
        
        # All retries exhausted - call failure callback if provided
        if self.config.failure_callback:
            self.config.failure_callback(self.config.max_attempts, last_exception)
        
        logger.error(f"{operation_name} failed after {self.config.max_attempts} attempts")
        raise last_exception
    
    def _calculate_wait_time(self, attempt: int) -> float:
        """Calculate wait time with exponential backoff and jitter."""
        # Exponential backoff
        wait_time = min(
            self.config.initial_wait * (self.config.exponential_base ** (attempt - 1)),
            self.config.max_wait
        )
        
        # Add jitter to prevent thundering herd
        if self.config.jitter:
            import random
            wait_time = wait_time * (0.5 + random.random())
        
        return wait_time
    
    def execute_with_fallback(self, operations: list, operation_name: str = "operation"):
        """Execute operations with automatic fallback chain."""
        last_exception = None
        
        for i, operation in enumerate(operations):
            try:
                if callable(operation):
                    result = operation()
                else:
                    # Assume it's a tuple of (func, args, kwargs)
                    func, args, kwargs = operation
                    result = func(*args, **kwargs)
                
                logger.info(f"Operation {operation_name} succeeded with fallback {i+1}")
                return result
                
            except Exception as e:
                last_exception = e
                logger.warning(f"Fallback {i+1} for {operation_name} failed: {e}")
                
                if i < len(operations) - 1:
                    # Wait before trying next fallback
                    time.sleep(1)
        
        logger.error(f"All fallbacks exhausted for {operation_name}")
        raise last_exception

class BatchRetryHandler(RetryHandler):
    """Retry handler optimized for batch operations."""
    
    def __init__(self, batch_size: int = 10, **kwargs):
        super().__init__(**kwargs)
        self.batch_size = batch_size
        self.max_batch_failures = kwargs.get("max_batch_failures", 0.1)  # 10% failure rate
    
    def execute_batch_with_retry(self, operations: list, batch_name: str = "batch") -> list:
        """Execute batch operations with failure handling."""
        results = []
        failed_operations = []
        
        for i in range(0, len(operations), self.batch_size):
            batch = operations[i:i + self.batch_size]
            batch_results = []
            
            for j, operation in enumerate(batch):
                try:
                    result = self.execute_with_retry(operation, f"{batch_name}_item_{i+j}")
                    batch_results.append({"success": True, "result": result, "index": i + j})
                except Exception as e:
                    batch_results.append({"success": False, "error": e, "index": i + j})
                    failed_operations.append((i + j, e))
            
            results.extend(batch_results)
            
            # Check batch failure rate
            failure_rate = len([r for r in batch_results if not r["success"]]) / len(batch)
            if failure_rate > self.max_batch_failures:
                logger.warning(f"Batch {batch_name} has high failure rate: {failure_rate:.1%}")
        
        # Log summary
        total_failures = len(failed_operations)
        if total_failures > 0:
            logger.warning(f"Batch {batch_name} completed with {total_failures} failures")
        else:
            logger.info(f"Batch {batch_name} completed successfully")
        
        return results