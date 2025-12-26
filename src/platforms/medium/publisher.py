"""Medium content publishing module."""

import json
import logging
from typing import Dict, Any, Optional

from ..base_adapter import PlatformContent, PublishingResult
from .auth import MediumAuth


logger = logging.getLogger(__name__)


class MediumPublisher:
    """Handles Medium content publishing."""
    
    def __init__(self, auth: MediumAuth):
        self.auth = auth
    
    def publish(self, content: PlatformContent, publication_id: Optional[str] = None) -> PublishingResult:
        """Publish content to Medium."""
        try:
            # Prepare post data
            post_data = self._prepare_post_data(content)
            
            # Determine endpoint
            if publication_id:
                endpoint = f"/publications/{publication_id}/posts"
            else:
                user_id = self.auth.user_info.get("id")
                if not user_id:
                    return PublishingResult(
                        success=False,
                        platform="medium",
                        error_message="User ID not available"
                    )
                endpoint = f"/users/{user_id}/posts"
            
            # Make API request
            response = self.auth.make_api_request("POST", endpoint, json=post_data)
            
            if response and response.status_code == 201:
                # Success
                result_data = response.json()
                post_data_response = result_data.get("data", {})
                
                result = PublishingResult(
                    success=True,
                    platform="medium",
                    article_id=post_data_response.get("id"),
                    url=post_data_response.get("url"),
                    metrics={
                        "title": content.title,
                        "publish_status": content.publish_status,
                        "publication_used": bool(publication_id)
                    }
                )
                
                logger.info(f"Content published to Medium: {post_data_response.get('url')}")
                return result
            
            elif response:
                error_msg = f"Medium API error: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return PublishingResult(
                    success=False,
                    platform="medium",
                    error_message=error_msg
                )
            else:
                error_msg = "Failed to connect to Medium API"
                logger.error(error_msg)
                return PublishingResult(
                    success=False,
                    platform="medium",
                    error_message=error_msg
                )
                
        except Exception as e:
            logger.error(f"Failed to publish to Medium: {e}")
            return PublishingResult(
                success=False,
                platform="medium",
                error_message=str(e)
            )
    
    def _prepare_post_data(self, content: PlatformContent) -> Dict[str, Any]:
        """Prepare content for Medium API."""
        post_data = {
            "title": content.title,
            "contentFormat": "html",
            "content": self._html_from_markdown(content.content),
            "tags": content.tags[:5],  # Medium limits to 5 tags
            "publishStatus": content.publish_status
        }
        
        # Add optional fields
        if content.description:
            post_data["content"] = f"<h2>{content.description}</h2>" + post_data["content"]
        
        if content.canonical_url:
            post_data["canonicalUrl"] = content.canonical_url
        
        return post_data
    
    def _html_from_markdown(self, markdown_content: str) -> str:
        """Convert markdown to HTML for Medium (basic conversion)."""
        # Simple markdown to HTML conversion
        # For production, consider using a proper markdown library
        html = markdown_content
        
        # Convert headings
        html = html.replace('### ', '<h3>').replace('\n### ', '</h3><h3>')
        html = html.replace('## ', '<h2>').replace('\n## ', '</h2><h2>')
        html = html.replace('# ', '<h1>').replace('\n# ', '</h1><h1>')
        
        # Convert bold and italic
        html = html.replace('**', '<strong>').replace('*', '<em>')
        
        # Convert lists
        lines = html.split('\n')
        in_list = False
        new_lines = []
        
        for line in lines:
            if line.strip().startswith('- '):
                if not in_list:
                    new_lines.append('<ul>')
                    in_list = True
                new_lines.append(f'<li>{line[2:]}</li>')
            else:
                if in_list:
                    new_lines.append('</ul>')
                    in_list = False
                
                if line.strip():
                    new_lines.append(f'<p>{line}</p>')
                else:
                    new_lines.append(line)
        
        if in_list:
            new_lines.append('</ul>')
        
        # Close any open tags
        html = '\n'.join(new_lines)
        html = html.replace('<h3>', '<h3>').replace('</h3>', '</h3>')
        html = html.replace('<h2>', '<h2>').replace('</h2>', '</h2>')
        html = html.replace('<h1>', '<h1>').replace('</h1>', '</h1>')
        
        return html
    
    def get_article_stats(self, article_id: str) -> Dict[str, Any]:
        """Get statistics for a published article."""
        try:
            response = self.auth.make_api_request("GET", f"/posts/{article_id}")
            
            if response and response.status_code == 200:
                data = response.json()
                article_data = data.get("data", {})
                
                return {
                    "views": article_data.get("virtuals", {}).get("totalViews", 0),
                    "reads": article_data.get("virtuals", {}).get("totalReads", 0),
                    "claps": article_data.get("virtuals", {}).get("totalClaps", 0),
                    "read_ratio": article_data.get("virtuals", {}).get("readRatio", 0),
                    "recommendations": article_data.get("virtuals", {}).get("recommendations", 0),
                    "published_at": article_data.get("firstPublishedAt"),
                    "updated_at": article_data.get("latestPublishedAt")
                }
            else:
                if response:
                    logger.error(f"Failed to get article stats: {response.status_code}")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting article stats: {e}")
            return {}