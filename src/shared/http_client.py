"""Resilient HTTP client with retry logic and error handling."""

import time
import logging
from typing import Dict, Any, Optional, Union
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


logger = logging.getLogger(__name__)


class HttpClient:
    """HTTP client with retry logic and error handling."""
    
    def __init__(self, timeout: int = 30, max_retries: int = 3):
        self.timeout = timeout
        self.max_retries = max_retries
        
        # Create session with retry strategy
        self.session = requests.Session()
        
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS", "POST", "PUT", "DELETE"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
    
    def get(self, url: str, **kwargs) -> requests.Response:
        """Make GET request with retry logic."""
        try:
            timeout = kwargs.pop('timeout', self.timeout)
            logger.debug(f"GET request to {url}")
            response = self.session.get(url, timeout=timeout, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"GET request to {url} failed: {e}")
            raise
    
    def post(self, url: str, data: Any = None, json: Any = None, **kwargs) -> requests.Response:
        """Make POST request with retry logic."""
        try:
            timeout = kwargs.pop('timeout', self.timeout)
            logger.debug(f"POST request to {url}")
            response = self.session.post(url, data=data, json=json, timeout=timeout, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"POST request to {url} failed: {e}")
            raise
    
    def put(self, url: str, data: Any = None, json: Any = None, **kwargs) -> requests.Response:
        """Make PUT request with retry logic."""
        try:
            timeout = kwargs.pop('timeout', self.timeout)
            logger.debug(f"PUT request to {url}")
            response = self.session.put(url, data=data, json=json, timeout=timeout, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"PUT request to {url} failed: {e}")
            raise
    
    def delete(self, url: str, **kwargs) -> requests.Response:
        """Make DELETE request with retry logic."""
        try:
            timeout = kwargs.pop('timeout', self.timeout)
            logger.debug(f"DELETE request to {url}")
            response = self.session.delete(url, timeout=timeout, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"DELETE request to {url} failed: {e}")
            raise
    
    def patch(self, url: str, data: Any = None, json: Any = None, **kwargs) -> requests.Response:
        """Make PATCH request with retry logic."""
        try:
            timeout = kwargs.pop('timeout', self.timeout)
            logger.debug(f"PATCH request to {url}")
            response = self.session.patch(url, data=data, json=json, timeout=timeout, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"PATCH request to {url} failed: {e}")
            raise
    
    def close(self) -> None:
        """Close the session."""
        self.session.close()