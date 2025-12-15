import asyncio
from typing import List, Optional
from datetime import datetime

from app.connectors.base import BaseConnector, DocumentMeta, FetchedDocument

# boto3 is optional - only import if available
try:
    import boto3
    from botocore.exceptions import ClientError
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False

class S3Connector(BaseConnector):
    """
    AWS S3 Connector for ingesting documents from S3 buckets.
    
    Usage:
        connector = S3Connector(
            bucket_name="my-docs-bucket",
            aws_access_key_id="...",
            aws_secret_access_key="...",
            region_name="us-east-1"
        )
    """
    
    def __init__(
        self,
        bucket_name: str,
        aws_access_key_id: Optional[str] = None,
        aws_secret_access_key: Optional[str] = None,
        region_name: str = "us-east-1",
        prefix: str = ""
    ):
        if not BOTO3_AVAILABLE:
            raise ImportError("boto3 is required for S3Connector. Install with: pip install boto3")
        
        self.bucket_name = bucket_name
        self.prefix = prefix
        self.client = boto3.client(
            's3',
            aws_access_key_id=aws_access_key_id,
            aws_secret_access_key=aws_secret_access_key,
            region_name=region_name
        )
    
    @property
    def source_type(self) -> str:
        return "s3"
    
    async def test_connection(self) -> bool:
        try:
            await asyncio.to_thread(self.client.head_bucket, Bucket=self.bucket_name)
            return True
        except ClientError:
            return False
    
    async def list_documents(self, path: Optional[str] = None) -> List[DocumentMeta]:
        prefix = path or self.prefix
        documents = []
        
        paginator = self.client.get_paginator('list_objects_v2')
        
        async def _list():
            for page in paginator.paginate(Bucket=self.bucket_name, Prefix=prefix):
                for obj in page.get('Contents', []):
                    key = obj['Key']
                    # Skip "folders" (keys ending in /)
                    if key.endswith('/'):
                        continue
                    
                    documents.append(DocumentMeta(
                        source_id=key,
                        name=key.split('/')[-1],
                        source_type=self.source_type,
                        mime_type=self._guess_mime_type(key),
                        size_bytes=obj.get('Size'),
                        last_modified=obj.get('LastModified'),
                        url=f"s3://{self.bucket_name}/{key}"
                    ))
            return documents
        
        return await asyncio.to_thread(lambda: list(_list()))
    
    async def fetch_document(self, source_id: str) -> FetchedDocument:
        def _fetch():
            response = self.client.get_object(Bucket=self.bucket_name, Key=source_id)
            content = response['Body'].read()
            return content, response.get('LastModified')
        
        content, last_modified = await asyncio.to_thread(_fetch)
        
        meta = DocumentMeta(
            source_id=source_id,
            name=source_id.split('/')[-1],
            source_type=self.source_type,
            mime_type=self._guess_mime_type(source_id),
            size_bytes=len(content),
            last_modified=last_modified,
            url=f"s3://{self.bucket_name}/{source_id}"
        )
        
        return FetchedDocument(meta=meta, content=content)
    
    def _guess_mime_type(self, key: str) -> Optional[str]:
        ext = key.lower().split('.')[-1] if '.' in key else None
        mime_map = {
            'pdf': 'application/pdf',
            'txt': 'text/plain',
            'csv': 'text/csv',
            'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        }
        return mime_map.get(ext)
