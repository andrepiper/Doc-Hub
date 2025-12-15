import asyncio
import httpx
from typing import List, Optional
from datetime import datetime

from app.connectors.base import BaseConnector, DocumentMeta, FetchedDocument

class ConfluenceConnector(BaseConnector):
    """
    Atlassian Confluence Connector for ingesting wiki pages.
    
    Usage:
        connector = ConfluenceConnector(
            base_url="https://yourcompany.atlassian.net/wiki",
            username="user@company.com",
            api_token="your-api-token"
        )
    """
    
    def __init__(
        self,
        base_url: str,
        username: str,
        api_token: str,
        space_key: Optional[str] = None
    ):
        self.base_url = base_url.rstrip('/')
        self.space_key = space_key
        self.auth = (username, api_token)
        self.client = httpx.AsyncClient(auth=self.auth, timeout=30.0)
    
    @property
    def source_type(self) -> str:
        return "confluence"
    
    async def test_connection(self) -> bool:
        try:
            response = await self.client.get(f"{self.base_url}/rest/api/space")
            return response.status_code == 200
        except Exception:
            return False
    
    async def list_documents(self, path: Optional[str] = None) -> List[DocumentMeta]:
        space = path or self.space_key
        documents = []
        start = 0
        limit = 50
        
        while True:
            url = f"{self.base_url}/rest/api/content"
            params = {
                "type": "page",
                "start": start,
                "limit": limit,
                "expand": "version,space"
            }
            if space:
                params["spaceKey"] = space
            
            response = await self.client.get(url, params=params)
            data = response.json()
            
            for page in data.get("results", []):
                documents.append(DocumentMeta(
                    source_id=page["id"],
                    name=page["title"],
                    source_type=self.source_type,
                    mime_type="text/html",
                    last_modified=datetime.fromisoformat(
                        page["version"]["when"].replace("Z", "+00:00")
                    ) if page.get("version", {}).get("when") else None,
                    url=f"{self.base_url}{page['_links']['webui']}"
                ))
            
            # Pagination
            if len(data.get("results", [])) < limit:
                break
            start += limit
        
        return documents
    
    async def fetch_document(self, source_id: str) -> FetchedDocument:
        # Fetch page content with body
        url = f"{self.base_url}/rest/api/content/{source_id}"
        params = {"expand": "body.storage,version,space"}
        
        response = await self.client.get(url, params=params)
        data = response.json()
        
        # Convert HTML body to text (basic)
        html_content = data.get("body", {}).get("storage", {}).get("value", "")
        
        meta = DocumentMeta(
            source_id=source_id,
            name=data["title"],
            source_type=self.source_type,
            mime_type="text/html",
            last_modified=datetime.fromisoformat(
                data["version"]["when"].replace("Z", "+00:00")
            ) if data.get("version", {}).get("when") else None,
            url=f"{self.base_url}{data['_links']['webui']}"
        )
        
        return FetchedDocument(meta=meta, content=html_content.encode('utf-8'))
    
    async def close(self):
        await self.client.aclose()
