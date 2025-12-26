"""Medium authentication and API client."""

import requests
from typing import Dict, Any, Optional
import logging

from ...shared.http_client import HttpClient


logger = logging.getLogger(__name__)


class MediumAuth:
    """Handles Medium authentication and API interactions."""
    
    def __init__(self, credentials: Dict[str, Any]):
        self.credentials = credentials
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.user_info: Optional[Dict[str, Any]] = None
        self.http_client = HttpClient()
        self.api_base = "https://api.medium.com/v1"
        self._setup_token()
    
    def _setup_token(self) -> None:
        """Setup access token from credentials."""
        # Check for direct token
        self.access_token = self.credentials.get("access_token")
        
        # Check for MEDIUM_TOKEN environment variable first
        import os
        env_token = os.environ.get("MEDIUM_TOKEN")
        if env_token:
            self.access_token = env_token
            self.credentials["access_token"] = env_token
        
        # Check for client credentials for OAuth
        if not self.access_token:
            self.client_id = self.credentials.get("client_id")
            self.client_secret = self.credentials.get("client_secret")
    
    def validate_credentials(self) -> bool:
        """Validate Medium credentials."""
        if self.access_token:
            # Test token by making a simple API call
            try:
                user_info = self.get_user_info()
                return user_info is not None
            except Exception as e:
                logger.error(f"Token validation failed: {e}")
                return False
        
        return False
    
    def get_user_info(self) -> Optional[Dict[str, Any]]:
        """Get current user information."""
        if not self.access_token:
            logger.error("No access token available")
            return None
        
        try:
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json",
                "Accept": "application/json"
            }
            
            response = self.http_client.get(
                f"{self.api_base}/me",
                headers=headers
            )
            
            if response.status_code == 200:
                user_data = response.json()
                self.user_info = user_data.get("data", {})
                return self.user_info
            else:
                logger.error(f"Failed to get user info: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            return None
    
    def get_user_publications(self) -> list:
        """Get list of user's publications."""
        if not self.user_info:
            self.user_info = self.get_user_info()
        
        if not self.user_info:
            return []
        
        user_id = self.user_info.get("id")
        if not user_id:
            return []
        
        try:
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }
            
            response = self.http_client.get(
                f"{self.api_base}/users/{user_id}/publications",
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get("data", [])
            else:
                logger.error(f"Failed to get publications: {response.status_code}")
                return []
                
        except Exception as e:
            logger.error(f"Error getting publications: {e}")
            return []
    
    def _refresh_access_token(self) -> bool:
        """Refresh the access token using refresh token."""
        if not self.refresh_token or not self.client_id or not self.client_secret:
            logger.error("Missing credentials for token refresh")
            return False
        
        try:
            token_data = {
                "refresh_token": self.refresh_token,
                "client_id": self.client_id,
                "client_secret": self.client_secret,
                "grant_type": "refresh_token"
            }
            
            response = self.http_client.post(
                "https://api.medium.com/v1/tokens",
                json=token_data
            )
            
            if response.status_code == 200:
                token_response = response.json()
                self.access_token = token_response.get("access_token")
                self.refresh_token = token_response.get("refresh_token", self.refresh_token)
                return True
            else:
                logger.error(f"Token refresh failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error refreshing token: {e}")
            return False
    
    def make_api_request(self, method: str, endpoint: str, **kwargs) -> Optional[requests.Response]:
        """Make authenticated API request to Medium."""
        if not self.access_token:
            logger.error("No access token available")
            return None
        
        headers = kwargs.pop("headers", {})
        headers.update({
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        })
        
        url = f"{self.api_base}{endpoint}"
        
        try:
            response = self.http_client.request(
                method=method,
                url=url,
                headers=headers,
                **kwargs
            )
            
            # Handle token expiration
            if response.status_code == 401:
                logger.info("Token expired, attempting refresh")
                if self._refresh_access_token():
                    # Retry request with new token
                    headers["Authorization"] = f"Bearer {self.access_token}"
                    response = self.http_client.request(
                        method=method,
                        url=url,
                        headers=headers,
                        **kwargs
                    )
            
            return response
            
        except Exception as e:
            logger.error(f"API request failed: {e}")
            return None