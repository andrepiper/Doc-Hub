import uuid
import numpy as np
from datetime import datetime, timezone
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from typing import List


from app.services.document_processor import document_processor
from app.services.vector_store import vector_store
from app.services.llm_service import llm_service
from app.core.config import settings
from app.core.utils import chunk_text

# Fix: Import schemas correctly based on where I put them. I put them in app/models/schemas.py
# But I might have aliased it or should import from app.models.schemas
from app.models.schemas import DocumentResponse, DocumentInfo, DocumentListResponse

router = APIRouter()

@router.post("", response_model=DocumentResponse, status_code=201)
async def upload_document_and_build_index(file: UploadFile = File(...)):
    document_id = str(uuid.uuid4())
    original_filename = file.filename
    
    # Save file to disk for preview (First, to avoid stream closed issues)
    try:
        save_path = f"saved_files/{document_id}_{original_filename}"
        content_bytes = await file.read()  # Read async
        file_size = len(content_bytes)  # Capture file size in bytes
        with open(save_path, "wb") as buffer:
             buffer.write(content_bytes)
        
        # Reset cursor for processing
        await file.seek(0)
    except Exception as e:
        print(f"Failed to save file: {e}")
    
    try:
        # Use new page extraction method
        pages = await document_processor.extract_pages_from_file(file)
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract text from file '{original_filename}': {str(e)}")

    # Aggregate text for DB storage (full text)
    full_text = "\n\n".join([p["text"] for p in pages])
    
    # Add to DB with metadata
    created_at = datetime.now(timezone.utc).isoformat()
    vector_store.add_document(document_id, original_filename, full_text, file_size=file_size, created_at=created_at)
    
    # Process Chunks with Page Metadata
    all_chunks = []
    all_metadatas = []
    
    for page in pages:
        page_text = page["text"]
        page_num = page["page_number"]
        
        # Chunk this page
        page_chunks = chunk_text(page_text, settings.TEXT_CHUNK_SIZE)
        
        for c in page_chunks:
            all_chunks.append(c)
            all_metadatas.append({"page_number": page_num})
    
    if not all_chunks:
        vector_store.set_failed_index(document_id, [])
        return DocumentResponse(document_id=document_id, filename=original_filename, message="Document uploaded but was empty or no text chunks generated, no vector index built.")
    
    try:
        chunk_embeddings_list = await llm_service.get_embeddings(all_chunks)
        if not chunk_embeddings_list:
            vector_store.set_failed_index(document_id, all_chunks)
            return DocumentResponse(document_id=document_id, filename=original_filename, message="Document uploaded, but failed to generate embeddings. No vector index built.")
        
        chunk_embeddings = np.array(chunk_embeddings_list).astype('float32')
        
        # Create index with metadata
        vector_store.create_index(document_id, chunk_embeddings, all_chunks, metadatas=all_metadatas)
        
        # Auto-focus on upload
        vector_store.set_focus(document_id)
        
    except HTTPException as e:
        vector_store.set_failed_index(document_id, all_chunks)
        raise HTTPException(status_code=e.status_code, detail=f"Failed to process document {document_id} ('{original_filename}') for vector search: {e.detail}")
    
    return DocumentResponse(document_id=document_id, filename=original_filename, message=f"Document '{original_filename}' uploaded and processed.")

@router.get("/{document_id}/download")
async def download_document(document_id: str):
    """Serve the document file."""
    import os
    from fastapi.responses import FileResponse
    
    # Simple search for the file prefix
    # In a real app, store the path in DB. Here we rely on naming convention.
    saved_dir = "saved_files"
    if not os.path.exists(saved_dir):
        raise HTTPException(status_code=404, detail="No files storage found.")
        
    for f in os.listdir(saved_dir):
        if f.startswith(f"{document_id}_"):
            file_path = os.path.join(saved_dir, f)
            return FileResponse(file_path, filename=f.split('_', 1)[1])
            
    raise HTTPException(status_code=404, detail="File not found.")

@router.get("/{document_id}/status", response_model=DocumentInfo) 
async def get_document_processing_status(document_id: str):
    doc_data = vector_store.get_document_metadata(document_id)
    if not doc_data:
        raise HTTPException(status_code=404, detail="Document not found or not processed.")
    
    filename = doc_data.get("filename")
    index_tuple = vector_store.get_index(document_id)
    
    indexed = False
    num_chunks = 0
    if index_tuple and index_tuple[0] and index_tuple[1]:
        indexed = True
        num_chunks = len(index_tuple[1])
    elif index_tuple and index_tuple[1]: 
        num_chunks = len(index_tuple[1])
        
    return DocumentInfo(
        document_id=document_id, 
        filename=filename, 
        num_chunks=num_chunks, 
        indexed=indexed,
        file_size=doc_data.get("file_size"),
        created_at=doc_data.get("created_at")
    )

@router.get("", response_model=DocumentListResponse)
async def list_all_documents():
    doc_infos: List[DocumentInfo] = []
    all_docs = vector_store.list_documents()
    
    for doc_id, data in all_docs.items():
        filename = data.get("filename")
        index_tuple = vector_store.get_index(doc_id)
        
        indexed = False
        num_chunks = 0
        if index_tuple and index_tuple[0] and index_tuple[1]:
            indexed = True
            num_chunks = len(index_tuple[1])
        elif index_tuple and index_tuple[1]:
            num_chunks = len(index_tuple[1])
        elif not index_tuple and data.get("text"):
             # Estimate chunks if text exists but no vector store entry
             num_chunks = len(chunk_text(data["text"], settings.TEXT_CHUNK_SIZE))

        doc_infos.append(DocumentInfo(
            document_id=doc_id, 
            filename=filename, 
            num_chunks=num_chunks, 
            indexed=indexed,
            file_size=data.get("file_size"),
            created_at=data.get("created_at")
        ))
    return DocumentListResponse(documents=doc_infos)

@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: str):
    """Delete a document and its index."""
    import os
    
    # Check if document exists
    doc_meta = vector_store.get_document_metadata(document_id)
    if not doc_meta:
        raise HTTPException(status_code=404, detail="Document not found.")

    # Delete from vector store
    success = vector_store.delete_document(document_id)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to delete document from index.")
        
    # Delete file from disk if it exists
    # We reconstruct the path based on the logic in upload (saved_files/{document_id}_{filename})
    saved_dir = "saved_files"
    filename = doc_meta.get("filename")
    
    if os.path.exists(saved_dir) and filename:
        file_path = os.path.join(saved_dir, f"{document_id}_{filename}")
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as e:
                print(f"Failed to remove file from disk: {e}")
                
    return None
