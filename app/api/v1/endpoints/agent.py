import re
from fastapi import APIRouter, Body, HTTPException

from app.models.schemas import QueryRequest, QueryResponse, AgentMessage, AgentInteractionResponse, SourceCitation
from app.services.vector_store import vector_store
from app.services.llm_service import llm_service
from app.core.config import settings

router = APIRouter()

def find_document_by_name(name_query: str):
    """Find a document by partial filename match (case-insensitive)."""
    all_docs = vector_store.list_documents()
    name_lower = name_query.lower().strip()
    
    for doc_id, data in all_docs.items():
        filename = data.get("filename", "").lower()
        # Match if the query is a substring of the filename (without extension)
        base_name = filename.rsplit('.', 1)[0].replace('_', ' ').replace('-', ' ')
        if name_lower in filename or name_lower in base_name:
            return doc_id, data.get("filename")
    return None, None

def build_sources_from_results(results: list, is_global: bool = False) -> list[SourceCitation]:
    """Build SourceCitation list from search results."""
    sources = []
    for i, res in enumerate(results, 1):
        meta = res.get('metadata', {})
        sources.append(SourceCitation(
            citation_id=i,
            document_id=res.get('document_id', ''),
            filename=res.get('filename') if is_global else None,
            excerpt=res.get('chunk', '')[:500],
            page_number=meta.get('page_number')
        ))
    return sources

@router.post("/documents/{document_id}/query_rag/", response_model=QueryResponse)
async def query_document_with_rag(document_id: str, query_request: QueryRequest = Body(...)):
    if not vector_store.get_document_metadata(document_id):
        raise HTTPException(status_code=404, detail="Document not found.")
    
    index_tuple = vector_store.get_index(document_id)
    if not index_tuple or not index_tuple[0] or not index_tuple[1]:
        raise HTTPException(status_code=404, detail=f"Document {document_id} is not indexed or has no content for querying.")
    
    user_query = query_request.query
    
    # Generate Embedding
    query_embedding_list = await llm_service.get_embeddings([user_query])
    if not query_embedding_list:
        raise HTTPException(status_code=500, detail="Failed to generate embedding for the query.")
    
    query_embedding = query_embedding_list[0]
    
    # Search Vector Store
    search_results = vector_store.search(document_id, query_embedding, k=settings.TOP_K_RESULTS)
    
    formatted_chunks = []
    for res in search_results:
        text = res.get('chunk', '')
        meta = res.get('metadata', {})
        page = meta.get('page_number', '?')
        formatted_chunks.append(f"Content: {text}\n[Source: Page {page}]")

    retrieved_context = "\n\n---\n\n".join(formatted_chunks)
    
    # Get RAG Answer
    ai_answer = await llm_service.get_rag_answer(retrieved_context, user_query)
    
    return QueryResponse(
        document_id=document_id,
        original_query=user_query,
        answer=ai_answer,
        retrieved_context=retrieved_context
    )

@router.post("/agent/converse/", response_model=AgentInteractionResponse)
async def converse_with_agent(message: AgentMessage = Body(...)):
    user_text_orig = message.text
    user_text_lower = user_text_orig.lower().strip()
    response_text = ""
    
    focused_doc_id = vector_store.get_focus()
    retrieved_context_for_response = None
    sources: list[SourceCitation] = []
    suggested_questions: list[str] = []
    user_query = user_text_orig  # Track actual query for follow-ups
    
    # Check for @document_name mention pattern (e.g., "@Apple" or "@Apple_Business")
    mention_match = re.search(r'@([^\s@]+)', user_text_orig)
    if mention_match:
        doc_name_query = mention_match.group(1)
        found_doc_id, found_filename = find_document_by_name(doc_name_query)
        
        if found_doc_id:
            vector_store.set_focus(found_doc_id)
            # Remove the @mention from the query for cleaner processing
            clean_query = re.sub(r'@[^\s@]+\s*', '', user_text_orig).strip()
            
            if clean_query:
                # User wants to ask a question about this document
                focused_doc_id = found_doc_id
                user_text_orig = clean_query
                user_query = clean_query
                # Fall through to the focused document query logic below
            else:
                response_text = f"Now focused on **{found_filename}**. What would you like to know about it?"
                return AgentInteractionResponse(
                    response_text=response_text,
                    focused_document_id=vector_store.get_focus(),
                    retrieved_context_for_answer=None,
                    suggested_questions=[],
                    sources=[]
                )
        else:
            response_text = f"I couldn't find a document matching '@{doc_name_query}'. Available documents:\n"
            all_docs = vector_store.list_documents()
            for doc_id, data in list(all_docs.items())[:5]:
                response_text += f"• {data.get('filename', 'Unknown')}\n"
            return AgentInteractionResponse(
                response_text=response_text,
                focused_document_id=vector_store.get_focus(),
                retrieved_context_for_answer=None,
                suggested_questions=[],
                sources=[]
            )
    
    # Legacy: focus on document by ID
    focus_match = re.search(r"(?:focus on document|talk about document|use document|document)\s*([a-f0-9\-]+)", user_text_lower, re.IGNORECASE)
    
    if focus_match:
        doc_id_candidate = focus_match.group(1)
        doc_metadata = vector_store.get_document_metadata(doc_id_candidate)
        if doc_metadata:
            vector_store.set_focus(doc_id_candidate)
            response_text = f"Okay, I'm now focused on document {doc_id_candidate} ('{doc_metadata.get('filename', 'N/A')}'). What would you like to ask?"
        else:
            response_text = f"Sorry, I couldn't find a document with ID {doc_id_candidate}. Please upload it or provide a valid ID."
            
    elif "what is the current focus" in user_text_lower or "which document" in user_text_lower:
        if focused_doc_id:
            doc_metadata = vector_store.get_document_metadata(focused_doc_id)
            if doc_metadata:
                 response_text = f"I am currently focused on document {focused_doc_id} ('{doc_metadata.get('filename', 'N/A')}')."
            else:
                 response_text = f"I was focused on document {focused_doc_id}, but it seems to be missing. Please select another."
                 vector_store.set_focus(None)
        else:
            response_text = "I am not currently focused on any specific document. You can use @document_name to focus on a specific document."
    
    elif "stop focusing" in user_text_lower or "clear focus" in user_text_lower:
        vector_store.set_focus(None)
        response_text = "Focus cleared. I am now searching across all documents."
            
    elif focused_doc_id:
        doc_metadata = vector_store.get_document_metadata(focused_doc_id)
        if not doc_metadata:
             response_text = f"Error: The focused document {focused_doc_id} is missing. Please select another."
             vector_store.set_focus(None)
        else:
            index_tuple = vector_store.get_index(focused_doc_id)
            if not index_tuple or not index_tuple[0] or not index_tuple[1]:
                response_text = f"Sorry, document {focused_doc_id} ('{doc_metadata.get('filename', 'N/A')}') is not properly indexed. Try re-uploading."
            else:
                try:
                    query_embedding_list = await llm_service.get_embeddings([user_query])
                    if not query_embedding_list: 
                        raise HTTPException(status_code=500, detail="Agent query embedding failed.")
                    
                    query_embedding = query_embedding_list[0]
                    results = vector_store.search(focused_doc_id, query_embedding, k=settings.TOP_K_RESULTS)
                    
                    # Build sources for the response
                    sources = build_sources_from_results(results, is_global=False)
                    
                    # Format context with citation markers
                    formatted_chunks = []
                    for i, res in enumerate(results, 1):
                        text = res.get('chunk', '')
                        meta = res.get('metadata', {})
                        page = meta.get('page_number', '?')
                        formatted_chunks.append(f"[{i}] Content: {text}\n[Source: Page {page}]")
                        
                    retrieved_context_for_response = "\n\n---\n\n".join(formatted_chunks)
                    ai_answer = await llm_service.get_rag_answer(retrieved_context_for_response, user_query)
                    response_text = ai_answer
                    
                    # Generate follow-up questions
                    suggested_questions = await llm_service.get_followup_questions(
                        retrieved_context_for_response, user_query, ai_answer
                    )
                except Exception as e:
                    response_text = f"Error processing query: {e}"

    else:
        # Global Search Mode
        try:
            query_embedding_list = await llm_service.get_embeddings([user_query])
            if not query_embedding_list: 
                raise HTTPException(status_code=500, detail="Agent query embedding failed.")
            
            query_embedding = query_embedding_list[0]
            
            # Search across ALL documents
            results = vector_store.search_all(query_embedding, k=settings.TOP_K_RESULTS)
            
            if not results:
                 response_text = "I couldn't find any relevant information across your documents to answer that."
            else:
                # Build sources for the response
                sources = build_sources_from_results(results, is_global=True)
                
                # Format context with source filenames AND page numbers
                formatted_chunks = []
                for i, res in enumerate(results, 1):
                    source = res.get('filename', 'Unknown File')
                    text = res.get('chunk', '')
                    meta = res.get('metadata', {})
                    page = meta.get('page_number', '?')
                    formatted_chunks.append(f"[{i}] Source: [{source}, Page {page}]\nContent: {text}")
                
                retrieved_context_for_response = "\n\n---\n\n".join(formatted_chunks)
                
                ai_answer = await llm_service.get_rag_answer(retrieved_context_for_response, user_query)
                response_text = ai_answer
                
                # Generate follow-up questions
                suggested_questions = await llm_service.get_followup_questions(
                    retrieved_context_for_response, user_query, ai_answer
                )
                
        except Exception as e:
            response_text = f"Error processing global search: {e}"

    return AgentInteractionResponse(
        response_text=response_text,
        focused_document_id=vector_store.get_focus(),
        retrieved_context_for_answer=retrieved_context_for_response,
        suggested_questions=suggested_questions,
        sources=sources
    )
