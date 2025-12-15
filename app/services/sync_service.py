"""
Sync Service for managing connector synchronization jobs.
Handles version tracking to avoid re-indexing unchanged documents.
"""
import hashlib
from typing import Dict, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field
from app.connectors.base import BaseConnector, FetchedDocument
from app.services.vector_store import vector_store
from app.services.llm_service import llm_service
from app.core.config import settings
from app.core.utils import chunk_text
import numpy as np
import uuid

@dataclass
class SyncConfig:
    """Configuration for a sync job."""
    config_id: str
    connector_type: str
    connector_config: Dict[str, Any]
    path: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_sync: Optional[datetime] = None
    documents_synced: int = 0

@dataclass
class DocumentVersion:
    """Track document versions to detect changes."""
    document_id: str
    source_id: str  # ID in the source system
    content_hash: str
    last_synced: datetime
    source_type: str

class SyncService:
    def __init__(self):
        self.sync_configs: Dict[str, SyncConfig] = {}
        self.document_versions: Dict[str, DocumentVersion] = {}  # source_id -> version
        self.sync_history: list = []
    
    def register_sync(
        self,
        connector_type: str,
        connector_config: Dict[str, Any],
        path: Optional[str] = None
    ) -> str:
        """Register a new sync configuration."""
        config_id = str(uuid.uuid4())
        self.sync_configs[config_id] = SyncConfig(
            config_id=config_id,
            connector_type=connector_type,
            connector_config=connector_config,
            path=path
        )
        return config_id
    
    def get_sync_configs(self) -> Dict[str, SyncConfig]:
        return self.sync_configs
    
    def _compute_hash(self, content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()
    
    def _needs_update(self, source_id: str, content: bytes) -> bool:
        """Check if document needs to be re-indexed."""
        content_hash = self._compute_hash(content)
        
        if source_id not in self.document_versions:
            return True
        
        existing = self.document_versions[source_id]
        return existing.content_hash != content_hash
    
    async def sync_connector(
        self,
        connector: BaseConnector,
        path: Optional[str] = None,
        config_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Sync documents from a connector.
        Only re-indexes documents that have changed.
        """
        stats = {
            "total_found": 0,
            "new": 0,
            "updated": 0,
            "skipped": 0,
            "errors": 0,
            "document_ids": []
        }
        
        async for fetched_doc in connector.fetch_all(path):
            stats["total_found"] += 1
            source_id = fetched_doc.meta.source_id
            
            try:
                # Check if update needed
                if not self._needs_update(source_id, fetched_doc.content):
                    stats["skipped"] += 1
                    continue
                
                is_new = source_id not in self.document_versions
                
                # Process document
                doc_id = str(uuid.uuid4())
                text_content = fetched_doc.content.decode('utf-8', errors='ignore')
                
                # Store in vector store
                vector_store.add_document(doc_id, fetched_doc.meta.name, text_content)
                
                # Chunk and embed
                chunks = chunk_text(text_content, settings.TEXT_CHUNK_SIZE)
                if chunks:
                    embeddings_list = await llm_service.get_embeddings(chunks)
                    if embeddings_list:
                        embeddings = np.array(embeddings_list).astype('float32')
                        vector_store.create_index(doc_id, embeddings, chunks)
                
                # Update version tracking
                self.document_versions[source_id] = DocumentVersion(
                    document_id=doc_id,
                    source_id=source_id,
                    content_hash=self._compute_hash(fetched_doc.content),
                    last_synced=datetime.utcnow(),
                    source_type=connector.source_type
                )
                
                stats["document_ids"].append(doc_id)
                if is_new:
                    stats["new"] += 1
                else:
                    stats["updated"] += 1
                    
            except Exception as e:
                print(f"Error syncing {source_id}: {e}")
                stats["errors"] += 1
        
        # Update sync config if provided
        if config_id and config_id in self.sync_configs:
            config = self.sync_configs[config_id]
            config.last_sync = datetime.utcnow()
            config.documents_synced = stats["new"] + stats["updated"]
        
        # Record history
        self.sync_history.append({
            "timestamp": datetime.utcnow().isoformat(),
            "config_id": config_id,
            "stats": stats
        })
        
        return stats

sync_service = SyncService()
