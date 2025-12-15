import asyncio
import httpx
from typing import List, Optional
from datetime import datetime

from app.connectors.base import BaseConnector, DocumentMeta, FetchedDocument

class SharePointConnector(BaseConnector):
    """
    Microsoft SharePoint Connector using Graph API.
    
    Usage:
        connector = SharePointConnector(
            tenant_id="your-tenant-id",
            client_id="your-app-client-id",
            client_secret="your-app-secret",
            site_id="your-sharepoint-site-id"
        )
    """
    
    def __init__(
        self,
        tenant_id: str,
        client_id: str,
        client_secret: str,
        site_id: str
    ):
        self.tenant_id = tenant_id
        self.client_id = client_id
        self.client_secret = client_secret
        self.site_id = site_id
        self.access_token: Optional[str] = None
        self.client = httpx.AsyncClient(timeout=30.0)
        self.graph_url = "https://graph.microsoft.com/v1.0"
    
    @property
    def source_type(self) -> str:
        return "sharepoint"
    
    async def _get_token(self) -> str:
        if self.access_token:
            return self.access_token
        
        token_url = f"https://login.microsoftonline.com/{self.tenant_id}/oauth2/v2.0/token"
        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials"
        }
        
        response = await self.client.post(token_url, data=data)
        self.access_token = response.json()["access_token"]
        return self.access_token
    
    async def _headers(self) -> dict:
        token = await self._get_token()
        return {"Authorization": f"Bearer {token}"}
    
    async def test_connection(self) -> bool:
        try:
            headers = await self._headers()
            response = await self.client.get(
                f"{self.graph_url}/sites/{self.site_id}",
                headers=headers
            )
            return response.status_code == 200
        except Exception:
            return False
    
    async def list_documents(self, path: Optional[str] = None) -> List[DocumentMeta]:
        headers = await self._headers()
        documents = []
        
        # List items in document library
        drive_url = f"{self.graph_url}/sites/{self.site_id}/drive/root/children"
        if path:
            drive_url = f"{self.graph_url}/sites/{self.site_id}/drive/root:/{path}:/children"
        
        response = await self.client.get(drive_url, headers=headers)
        data = response.json()
        
        for item in data.get("value", []):
            if item.get("file"):  # Only files, not folders
                documents.append(DocumentMeta(
                    source_id=item["id"],
                    name=item["name"],
                    source_type=self.source_type,
                    mime_type=item.get("file", {}).get("mimeType"),
                    size_bytes=item.get("size"),
                    last_modified=datetime.fromisoformat(
                        item["lastModifiedDateTime"].replace("Z", "+00:00")
                    ) if item.get("lastModifiedDateTime") else None,
                    url=item.get("webUrl")
                ))
        
        return documents
    
    async def fetch_document(self, source_id: str) -> FetchedDocument:
        headers = await self._headers()
        
        # Get item metadata
        meta_url = f"{self.graph_url}/sites/{self.site_id}/drive/items/{source_id}"
        meta_response = await self.client.get(meta_url, headers=headers)
        item = meta_response.json()
        
        # Download content
        content_url = f"{meta_url}/content"
        content_response = await self.client.get(content_url, headers=headers, follow_redirects=True)
        
        meta = DocumentMeta(
            source_id=source_id,
            name=item["name"],
            source_type=self.source_type,
            mime_type=item.get("file", {}).get("mimeType"),
            size_bytes=len(content_response.content),
            last_modified=datetime.fromisoformat(
                item["lastModifiedDateTime"].replace("Z", "+00:00")
            ) if item.get("lastModifiedDateTime") else None,
            url=item.get("webUrl")
        )
        
        return FetchedDocument(meta=meta, content=content_response.content)
    
    async def close(self):
        await self.client.aclose()
