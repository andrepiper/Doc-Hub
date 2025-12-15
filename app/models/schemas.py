from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class DocumentResponse(BaseModel):
    document_id: str = Field(..., description="Unique identifier for the uploaded document.")
    filename: Optional[str] = Field(None, description="Original filename of the uploaded document.")
    message: str = Field("Document uploaded and processed for vector search.", description="Status message.")

class QueryRequest(BaseModel):
    query: str = Field(..., description="The natural language question or search query for the document.")

class QueryResponse(BaseModel):
    document_id: str = Field(..., description="Identifier of the queried document.")
    original_query: str = Field(..., description="The user's original query.")
    answer: str = Field(..., description="The AI-generated answer or insight.")
    retrieved_context: Optional[str] = Field(None, description="The context retrieved and used for generating the answer.")

class AgentMessage(BaseModel):
    text: str = Field(..., description="The user's message to the agent.")

class AgentInteractionResponse(BaseModel):
    response_text: str = Field(..., description="The agent's response message.")
    focused_document_id: Optional[str] = Field(None, description="The document ID currently in agent's focus, if any.")
    retrieved_context_for_answer: Optional[str] = Field(None, description="Context chunks used if the response is an answer to a query.")
    suggested_questions: List[str] = Field(default_factory=list, description="Follow-up questions the user might ask.")
    sources: List["SourceCitation"] = Field(default_factory=list, description="Source citations with excerpts.")

class DocumentInfo(BaseModel):
    document_id: str
    filename: Optional[str]
    num_chunks: int
    indexed: bool
    file_size: Optional[int] = Field(None, description="File size in bytes")
    created_at: Optional[str] = Field(None, description="ISO datetime when document was added")

class DocumentListResponse(BaseModel):
    documents: List[DocumentInfo]

# --- Enterprise Search Schemas ---
class SearchRequest(BaseModel):
    query: str = Field(..., description="The search query.")

class SourceCitation(BaseModel):
    citation_id: int = Field(..., description="Citation number [1], [2], etc.")
    document_id: str
    filename: Optional[str]
    excerpt: str = Field(..., description="Relevant excerpt from the source.")
    page_number: Optional[int] = Field(None, description="Page number where the content is found.")

class SearchResponse(BaseModel):
    query: str
    answer: str = Field(..., description="AI-generated answer with inline [1][2] citations.")
    sources: List[SourceCitation] = Field(default_factory=list)
