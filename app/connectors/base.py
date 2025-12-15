from abc import ABC, abstractmethod
from typing import List, Optional, AsyncIterator
from dataclasses import dataclass
from datetime import datetime

@dataclass
class DocumentMeta:
    """Metadata for a document from an external source."""
    source_id: str  # Unique ID within the source (e.g., S3 key, Confluence page ID)
    name: str
    source_type: str  # "s3", "confluence", "sharepoint", "gdrive"
    mime_type: Optional[str] = None
    size_bytes: Optional[int] = None
    last_modified: Optional[datetime] = None
    url: Optional[str] = None  # Link back to original

@dataclass 
class FetchedDocument:
    """A document fetched from an external source."""
    meta: DocumentMeta
    content: bytes

class BaseConnector(ABC):
    """Abstract base class for enterprise data source connectors."""
    
    @property
    @abstractmethod
    def source_type(self) -> str:
        """Return the source type identifier (e.g., 's3', 'confluence')."""
        pass
    
    @abstractmethod
    async def test_connection(self) -> bool:
        """Test if the connection to the source is valid."""
        pass
    
    @abstractmethod
    async def list_documents(self, path: Optional[str] = None) -> List[DocumentMeta]:
        """
        List available documents from the source.
        Args:
            path: Optional path/folder to list from (e.g., S3 prefix, Confluence space)
        """
        pass
    
    @abstractmethod
    async def fetch_document(self, source_id: str) -> FetchedDocument:
        """
        Fetch a single document by its source ID.
        Args:
            source_id: The unique identifier for the document in this source
        """
        pass
    
    async def fetch_all(self, path: Optional[str] = None) -> AsyncIterator[FetchedDocument]:
        """
        Convenience method to list and fetch all documents.
        Yields documents one at a time for memory efficiency.
        """
        docs = await self.list_documents(path)
        for doc_meta in docs:
            try:
                yield await self.fetch_document(doc_meta.source_id)
            except Exception as e:
                print(f"Error fetching {doc_meta.source_id}: {e}")
                continue
