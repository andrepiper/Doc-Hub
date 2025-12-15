from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field
from typing import Optional, Literal
from enum import Enum

from app.connectors.base import BaseConnector
from app.connectors.s3 import S3Connector
from app.connectors.confluence import ConfluenceConnector
from app.connectors.sharepoint import SharePointConnector
from app.connectors.gdrive import GoogleDriveConnector
from app.services.document_processor import document_processor
from app.services.vector_store import vector_store
from app.services.llm_service import llm_service
from app.core.config import settings
from app.core.utils import chunk_text

import numpy as np
import uuid

router = APIRouter()

class ConnectorType(str, Enum):
    s3 = "s3"
    confluence = "confluence"
    sharepoint = "sharepoint"
    gdrive = "gdrive"

class ConnectorConfig(BaseModel):
    type: ConnectorType
    # S3
    bucket_name: Optional[str] = None
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: Optional[str] = "us-east-1"
    s3_prefix: Optional[str] = ""
    # Confluence
    confluence_url: Optional[str] = None
    confluence_username: Optional[str] = None
    confluence_api_token: Optional[str] = None
    confluence_space: Optional[str] = None
    # SharePoint
    sharepoint_tenant_id: Optional[str] = None
    sharepoint_client_id: Optional[str] = None
    sharepoint_client_secret: Optional[str] = None
    sharepoint_site_id: Optional[str] = None
    # Google Drive
    gdrive_service_account_file: Optional[str] = None
    gdrive_folder_id: Optional[str] = None

class IngestRequest(BaseModel):
    connector: ConnectorConfig
    path: Optional[str] = Field(None, description="Optional path/folder to ingest from")

class IngestResponse(BaseModel):
    message: str
    documents_ingested: int
    document_ids: list[str]

@router.post("/ingest", response_model=IngestResponse)
async def ingest_from_connector(request: IngestRequest = Body(...)):
    """Ingest documents from an enterprise connector."""
    connector: BaseConnector
    
    try:
        if request.connector.type == ConnectorType.s3:
            connector = S3Connector(
                bucket_name=request.connector.bucket_name,
                aws_access_key_id=request.connector.aws_access_key_id,
                aws_secret_access_key=request.connector.aws_secret_access_key,
                region_name=request.connector.aws_region,
                prefix=request.connector.s3_prefix or ""
            )
        elif request.connector.type == ConnectorType.confluence:
            connector = ConfluenceConnector(
                base_url=request.connector.confluence_url,
                username=request.connector.confluence_username,
                api_token=request.connector.confluence_api_token,
                space_key=request.connector.confluence_space
            )
        elif request.connector.type == ConnectorType.sharepoint:
            connector = SharePointConnector(
                tenant_id=request.connector.sharepoint_tenant_id,
                client_id=request.connector.sharepoint_client_id,
                client_secret=request.connector.sharepoint_client_secret,
                site_id=request.connector.sharepoint_site_id
            )
        elif request.connector.type == ConnectorType.gdrive:
            connector = GoogleDriveConnector(
                service_account_file=request.connector.gdrive_service_account_file,
                folder_id=request.connector.gdrive_folder_id
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unknown connector type: {request.connector.type}")
    except ImportError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Test connection
    if not await connector.test_connection():
        raise HTTPException(status_code=400, detail="Failed to connect to the data source. Check credentials.")
    
    # Ingest documents
    document_ids = []
    async for fetched_doc in connector.fetch_all(request.path):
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
        
        document_ids.append(doc_id)
    
    # Cleanup
    if hasattr(connector, 'close'):
        await connector.close()
    
    return IngestResponse(
        message=f"Successfully ingested {len(document_ids)} documents from {request.connector.type}",
        documents_ingested=len(document_ids),
        document_ids=document_ids
    )
