import asyncio
from typing import List, Optional
from datetime import datetime

from app.connectors.base import BaseConnector, DocumentMeta, FetchedDocument

# google-api-python-client is optional
try:
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaIoBaseDownload
    import io
    GOOGLE_API_AVAILABLE = True
except ImportError:
    GOOGLE_API_AVAILABLE = False

class GoogleDriveConnector(BaseConnector):
    """
    Google Drive Connector using Service Account.
    
    Usage:
        connector = GoogleDriveConnector(
            service_account_file="path/to/service-account.json",
            folder_id="optional-folder-id"
        )
    """
    
    def __init__(
        self,
        service_account_file: str,
        folder_id: Optional[str] = None
    ):
        if not GOOGLE_API_AVAILABLE:
            raise ImportError(
                "google-api-python-client is required. "
                "Install with: pip install google-api-python-client google-auth"
            )
        
        self.folder_id = folder_id
        credentials = service_account.Credentials.from_service_account_file(
            service_account_file,
            scopes=['https://www.googleapis.com/auth/drive.readonly']
        )
        self.service = build('drive', 'v3', credentials=credentials)
    
    @property
    def source_type(self) -> str:
        return "gdrive"
    
    async def test_connection(self) -> bool:
        try:
            await asyncio.to_thread(
                self.service.files().list(pageSize=1).execute
            )
            return True
        except Exception:
            return False
    
    async def list_documents(self, path: Optional[str] = None) -> List[DocumentMeta]:
        folder = path or self.folder_id
        documents = []
        page_token = None
        
        query = "mimeType != 'application/vnd.google-apps.folder' and trashed = false"
        if folder:
            query = f"'{folder}' in parents and " + query
        
        while True:
            def _list():
                return self.service.files().list(
                    q=query,
                    spaces='drive',
                    fields='nextPageToken, files(id, name, mimeType, size, modifiedTime, webViewLink)',
                    pageToken=page_token,
                    pageSize=100
                ).execute()
            
            results = await asyncio.to_thread(_list)
            
            for file in results.get('files', []):
                documents.append(DocumentMeta(
                    source_id=file['id'],
                    name=file['name'],
                    source_type=self.source_type,
                    mime_type=file.get('mimeType'),
                    size_bytes=int(file['size']) if file.get('size') else None,
                    last_modified=datetime.fromisoformat(
                        file['modifiedTime'].replace('Z', '+00:00')
                    ) if file.get('modifiedTime') else None,
                    url=file.get('webViewLink')
                ))
            
            page_token = results.get('nextPageToken')
            if not page_token:
                break
        
        return documents
    
    async def fetch_document(self, source_id: str) -> FetchedDocument:
        # Get metadata
        def _get_meta():
            return self.service.files().get(
                fileId=source_id,
                fields='id, name, mimeType, size, modifiedTime, webViewLink'
            ).execute()
        
        file_meta = await asyncio.to_thread(_get_meta)
        
        # Download content
        def _download():
            request = self.service.files().get_media(fileId=source_id)
            buffer = io.BytesIO()
            downloader = MediaIoBaseDownload(buffer, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
            return buffer.getvalue()
        
        content = await asyncio.to_thread(_download)
        
        meta = DocumentMeta(
            source_id=source_id,
            name=file_meta['name'],
            source_type=self.source_type,
            mime_type=file_meta.get('mimeType'),
            size_bytes=len(content),
            last_modified=datetime.fromisoformat(
                file_meta['modifiedTime'].replace('Z', '+00:00')
            ) if file_meta.get('modifiedTime') else None,
            url=file_meta.get('webViewLink')
        )
        
        return FetchedDocument(meta=meta, content=content)
