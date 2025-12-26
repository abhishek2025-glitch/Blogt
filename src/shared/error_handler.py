"""Error handling and fallback chain management."""

import logging
from typing import List, Callable, Any, Optional
import time
from dataclasses import dataclass
import traceback

logger = logging.getLogger(__name__)

@dataclass
class ErrorContext:
    """Context information for error handling."""
    error: Exception
    operation: str
    attempt: int
    max_attempts: int
    context_data: dict

class FallbackChain:
    """Manages a chain of fallback operations."""
    
    def __init__(self, name: str):
        self.name = name
        self.fallbacks: List[tuple] = []  # (callback, description)
        self.logger = logging.getLogger(f"{__name__}.{name}")
    
    def add_fallback(self, callback: Callable, description: str = "") -> None:
        """Add a fallback operation to the chain."""
        self.fallbacks.append((callback, description))
    
    def execute(self, primary_action: Callable, *args, **kwargs) -> Any:
        """Execute primary action with fallback chain."""
        last_error = None
        
        try:
            # Try primary action first
            return primary_action(*args, **kwargs)
        except Exception as e:
            last_error = e
            self.logger.warning(f"Primary action failed in {self.name}: {e}")
            
            # Try fallbacks in order
            for i, (fallback, description) in enumerate(self.fallbacks):
                try:
                    self.logger.info(f"Trying fallback {i+1}: {description}")
                    return fallback(*args, **kwargs)
                except Exception as fe:
                    self.logger.warning(f"Fallback {i+1} failed: {fe}")
                    continue
        
        # All fallbacks failed
        if last_error:
            raise last_error
        
        return None

class ErrorHandler:
    """Central error handling and recovery system."""
    
    def __init__(self, email_alerts: bool = False, log_level: str = "WARNING"):
        self.email_alerts = email_alerts
        self.log_level = getattr(logging, log_level.upper(), logging.WARNING)
        self.error_history = []
        self.recovery_strategies = {
            "network": self._handle_network_error,
            "authentication": self._handle_auth_error,
            "rate_limit": self._handle_rate_limit_error,
            "validation": self._handle_validation_error,
            "service_unavailable": self._handle_service_unavailable
        }
    
    def handle_error(self, error: Exception, operation: str = "unknown", context: dict = None) -> dict:
        """Handle an error with appropriate recovery strategy."""
        error_type = self._categorize_error(error)
        error_context = ErrorContext(
            error=error,
            operation=operation,
            attempt=context.get("attempt", 1) if context else 1,
            max_attempts=context.get("max_attempts", 3) if context else 3,
            context_data=context or {}
        )
        
        # Log error
        self._log_error(error_context)
        
        # Store error in history
        self.error_history.append({
            "timestamp": time.time(),
            "error_type": error_type,
            "operation": operation,
            "message": str(error),
            "traceback": traceback.format_exc()
        })
        
        # Apply recovery strategy
        recovery_result = self.recovery_strategies.get(error_type, self._handle_generic_error)(error_context)
        
        return recovery_result
    
    def _categorize_error(self, error: Exception) -> str:
        """Categorize error for appropriate handling."""
        error_str = str(error).lower()
        
        if any(net_err in error_str for net_err in ["network", "connection", "timeout", "ssl"]):
            return "network"
        elif any(auth_err in error_str for auth_err in ["auth", "unauthorized", "token", "credential"]):
            return "authentication"
        elif "rate" in error_str or "limit" in error_str:
            return "rate_limit"
        elif any(val_err in error_str for val_err in ["validation", "invalid", "schema"]):
            return "validation"
        elif any(srv_err in error_str for srv_err in ["service unavailable", "503", "500", "server error"]):
            return "service_unavailable"
        else:
            return "generic"
    
    def _handle_network_error(self, context: ErrorContext) -> dict:
        """Handle network-related errors."""
        if context.attempt < context.max_attempts:
            wait_time = 2 ** context.attempt  # Exponential backoff
            time.sleep(wait_time)
            
            return {
                "action": "retry",
                "wait_time": wait_time,
                "message": f"Network error, retrying in {wait_time}s"
            }
        
        return {
            "action": "fail",
            "message": "Max network retries exceeded"
        }
    
    def _handle_auth_error(self, context: ErrorContext) -> dict:
        """Handle authentication errors."""
        if "token" in str(context.error).lower():
            # Try token refresh if available
            token_refresh_func = context.context_data.get("token_refresh")
            if token_refresh_func and callable(token_refresh_func):
                try:
                    token_refresh_func()
                    return {
                        "action": "retry_after_refresh",
                        "message": "Attempting token refresh"
                    }
                except Exception:
                    pass
        
        return {
            "action": "fail",
            "message": "Authentication failed - invalid or expired credentials"
        }
    
    def _handle_rate_limit_error(self, context: ErrorContext) -> dict:
        """Handle rate limiting errors."""
        # Get rate limit info from context if available
        retry_after = context.context_data.get("retry_after", 60)
        wait_time = max(retry_after, 60)
        
        return {
            "action": "retry_after_wait",
            "wait_time": wait_time,
            "message": f"Rate limited, waiting {wait_time}s"
        }
    
    def _handle_validation_error(self, context: ErrorContext) -> dict:
        """Handle data validation errors."""
        suggestions = context.context_data.get("validation_suggestions", [])
        
        return {
            "action": "retry_with_fixes",
            "suggestions": suggestions,
            "message": f"Validation failed: {str(context.error)}"
        }
    
    def _handle_service_unavailable(self, context: ErrorContext) -> dict:
        """Handle service unavailable errors."""
        return {
            "action": "retry_with_backoff",
            "wait_time": min(300, 2 ** context.attempt),  # Max 5 minutes
            "message": "Service temporarily unavailable"
        }
    
    def _handle_generic_error(self, context: ErrorContext) -> dict:
        """Handle generic errors."""
        if context.attempt < context.max_attempts:
            return {
                "action": "retry",
                "wait_time": 1,
                "message": f"Retrying operation ({context.attempt}/{context.max_attempts})"
            }
        
        return {
            "action": "fail",
            "message": f"Max retries exceeded: {str(context.error)}"
        }
    
    def _log_error(self, context: ErrorContext) -> None:
        """Log error with context."""
        if context.attempt == 1:
            logger.log(self.log_level, f"Error in {context.operation}: {context.error}")
        else:
            logger.log(self.log_level, f"Retry {context.attempt}/{context.max_attempts} for {context.operation}: {context.error}")
    
    def get_error_summary(self, last_minutes: int = 60) -> dict:
        """Get summary of recent errors."""
        cutoff_time = time.time() - (last_minutes * 60)
        
        recent_errors = [error for error in self.error_history if error["timestamp"] > cutoff_time]
        
        error_types = {}
        operations = {}
        
        for error in recent_errors:
            error_type = error["error_type"]
            error_types[error_type] = error_types.get(error_type, 0) + 1
            
            operation = error["operation"]
            operations[operation] = operations.get(operation, 0) + 1
        
        return {
            "total_errors": len(recent_errors),
            "period_minutes": last_minutes,
            "error_types": error_types,
            "operations": operations,
            "most_recent": recent_errors[-1]["message"] if recent_errors else "No recent errors"
        }
    
    def create_fallback_chain(self, name: str, fallbacks: List[Callable]) -> FallbackChain:
        """Create a fallback chain for an operation."""
        chain = FallbackChain(name)
        for i, fallback in enumerate(fallbacks):
            chain.add_fallback(fallback, f"Fallback {i+1}")
        
        return chain