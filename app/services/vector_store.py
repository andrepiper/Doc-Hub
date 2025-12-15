"""
Vector Store Service using ChromaDB for persistent storage.
Updated for ChromaDB 0.4+ API.
"""
import chromadb
from typing import Dict, Optional, List, Any
from app.core.config import settings

class VectorStore:
    def __init__(self):
        # Initialize ChromaDB with new persistent client API
        self.client = chromadb.PersistentClient(path=settings.CHROMA_PERSIST_DIR)
        
        # Main collection for documents
        self.collection = self.client.get_or_create_collection(
            name="documents",
            metadata={"hnsw:space": "cosine"}
        )
        
        # Document metadata store
        self.documents_db: Dict[str, Dict[str, str]] = {}
        
        # Agent context
        self.agent_context: Dict[str, Any] = {"current_document_id": None}
        
        # Load existing documents from ChromaDB metadata
        self._load_existing_docs()
    
    def _load_existing_docs(self):
        """Load document metadata from existing ChromaDB data."""
        try:
            results = self.collection.get()
            if results and results.get("metadatas"):
                for metadata in results["metadatas"]:
                    doc_id = metadata.get("document_id")
                    if doc_id and doc_id not in self.documents_db:
                        self.documents_db[doc_id] = {
                            "filename": metadata.get("filename", "Unknown"),
                            "text": "",
                            "file_size": metadata.get("file_size"),
                            "created_at": metadata.get("created_at")
                        }
        except Exception as e:
            print(f"Error loading existing docs: {e}")

    def add_document(self, document_id: str, filename: str, text: str, file_size: Optional[int] = None, created_at: Optional[str] = None):
        self.documents_db[document_id] = {
            "text": text, 
            "filename": filename,
            "file_size": file_size,
            "created_at": created_at
        }

    def get_document_metadata(self, document_id: str) -> Optional[Dict[str, str]]:
        return self.documents_db.get(document_id)
    
    def list_documents(self) -> Dict[str, Dict[str, str]]:
        return self.documents_db

    def create_index(self, document_id: str, embeddings: List[List[float]], chunks: List[str], metadatas: Optional[List[Dict[str, Any]]] = None):
        """Add document chunks to ChromaDB."""
        ids = [f"{document_id}_{i}" for i in range(len(chunks))]
        
        # Base metadata from document
        doc_data = self.documents_db.get(document_id, {})
        base_filename = doc_data.get("filename", "Unknown")
        file_size = doc_data.get("file_size")
        created_at = doc_data.get("created_at")
        
        # Merge provided metadata with base metadata
        final_metadatas = []
        for i in range(len(chunks)):
            meta = {
                "document_id": document_id,
                "filename": base_filename,
                "chunk_index": i,
                "file_size": file_size,
                "created_at": created_at
            }
            if metadatas and i < len(metadatas):
                meta.update(metadatas[i])
            final_metadatas.append(meta)
        
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=final_metadatas
        )

    def get_index(self, document_id: str) -> Optional[tuple]:
        """Check if document is indexed."""
        results = self.collection.get(
            where={"document_id": document_id}
        )
        if results and results.get("documents"):
            return (True, results["documents"])
        return None
    
    def set_failed_index(self, document_id: str, chunks: List[str]):
        """Mark document as failed."""
        pass

    def search(self, document_id: str, query_embedding: List[float], k: int = 3) -> List[Dict[str, Any]]:
        """Search within a specific document."""
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            where={"document_id": document_id}
        )
        
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]
        
        formatted_results = []
        for i, doc in enumerate(docs):
            meta = metas[i] if i < len(metas) else {}
            dist = dists[i] if i < len(dists) else 0.0
            formatted_results.append({
                "chunk": doc,
                "metadata": meta,
                "distance": dist,
                "filename": meta.get("filename", "Unknown"),
                "document_id": meta.get("document_id", document_id)
            })
            
        return formatted_results
    
    def search_all(self, query_embedding: List[float], k: int = 5) -> List[Dict[str, Any]]:
        """Search across all documents."""
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=k
        )
        
        all_results = []
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        
        for i, doc in enumerate(documents):
            meta = metadatas[i] if i < len(metadatas) else {}
            dist = distances[i] if i < len(distances) else 0
            all_results.append({
                "document_id": meta.get("document_id", "unknown"),
                "filename": meta.get("filename", "Unknown"),
                "chunk": doc,
                "distance": dist,
                "metadata": meta  # Include full metadata including page_number
            })
        
        return all_results
    
    def set_focus(self, document_id: Optional[str]):
        self.agent_context["current_document_id"] = document_id

    def get_focus(self) -> Optional[str]:
        return self.agent_context.get("current_document_id")

    def delete_document(self, document_id: str) -> bool:
        """Delete a document from the store and index."""
        try:
            # 1. Remove from in-memory metadata
            if document_id in self.documents_db:
                del self.documents_db[document_id]
            
            # 2. Remove from ChromaDB collection
            self.collection.delete(
                where={"document_id": document_id}
            )
            return True
        except Exception as e:
            print(f"Error deleting document {document_id}: {e}")
            return False

vector_store = VectorStore()
