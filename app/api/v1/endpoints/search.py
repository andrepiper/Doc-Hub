import logging
from fastapi import APIRouter, Body, HTTPException

from app.models.schemas import SearchRequest, SearchResponse, SourceCitation
from app.services.vector_store import vector_store
from app.services.llm_service import llm_service
from app.core.config import settings

logger = logging.getLogger("api.search")

router = APIRouter()

@router.post("", response_model=SearchResponse)
async def enterprise_search(request: SearchRequest = Body(...)):
    """
    Search across all uploaded documents and return an answer with citations.
    """
    query = request.query
    logger.info(f"🔍 Search query received: '{query}'")
    
    # 1. Generate query embedding
    logger.info("Generating query embedding...")
    query_embedding_list = await llm_service.get_embeddings([query])
    if not query_embedding_list:
        logger.error("❌ Failed to generate query embedding")
        raise HTTPException(status_code=500, detail="Failed to generate query embedding.")
    
    # Flatten and convert to list for ChromaDB compatibility
    # get_embeddings returns [[...embedding...]], we need just [...embedding...]
    query_embedding = query_embedding_list[0]  # Get first embedding (1D list)
    logger.info(f"✅ Query embedding generated (length: {len(query_embedding)})")
    
    # 2. Search across all documents
    logger.info(f"Searching across all documents (k={settings.TOP_K_RESULTS})...")
    results = vector_store.search_all(query_embedding, k=settings.TOP_K_RESULTS)
    
    if not results:
        logger.warning("⚠️ No relevant documents found")
        return SearchResponse(
            query=query,
            answer="No relevant documents found. Please upload documents first.",
            sources=[]
        )
    
    logger.info(f"✅ Found {len(results)} relevant chunks")
    
    # 3. Build context with citation markers
    context_parts = []
    sources = []
    for i, result in enumerate(results):
        citation_id = i + 1
        meta = result.get('metadata', {})
        page_info = f", Page {meta.get('page_number')}" if meta.get('page_number') else ""
        context_parts.append(f"[{citation_id}] {result['chunk']} (Source: {result['filename']}{page_info})")
        
        sources.append(SourceCitation(
            citation_id=citation_id,
            document_id=result.get("document_id"),
            filename=result.get("filename"),
            excerpt=result["chunk"][:200] + "..." if len(result["chunk"]) > 200 else result["chunk"],
            page_number=meta.get('page_number')
        ))
    
    context = "\n\n".join(context_parts)
    logger.info(f"📝 Context built with {len(sources)} citations")
    
    # 4. Get citation-aware answer
    logger.info("Generating answer with LLM...")
    answer = await llm_service.get_enterprise_search_answer(context, query)
    logger.info(f"✅ Answer generated (length: {len(answer)} chars)")
    
    response = SearchResponse(
        query=query,
        answer=answer,
        sources=sources
    )
    logger.info(f"📤 Returning response with {len(sources)} sources")
    return response
