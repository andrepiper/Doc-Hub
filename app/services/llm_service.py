"""
LLM Service with support for:
- Local embeddings (SentenceTransformers) 
- Google Gemini for AI synthesis
- Ollama for offline LLM inference
- Fallback to OpenAI if needed
"""
import asyncio
from typing import List, Optional
from fastapi import HTTPException
from app.core.config import settings

# Lazy load models to avoid import overhead when not needed
_openai_client = None
_gemini_model = None
_local_model = None
_ollama_available = None

def _check_ollama_available():
    """Check if Ollama server is running."""
    global _ollama_available
    if _ollama_available is None:
        try:
            import httpx
            response = httpx.get(f"{settings.OLLAMA_BASE_URL}/api/tags", timeout=2.0)
            _ollama_available = response.status_code == 200
            if _ollama_available:
                print(f"🦙 Ollama server detected at {settings.OLLAMA_BASE_URL}")
        except:
            _ollama_available = False
    return _ollama_available

def _get_openai_client():
    global _openai_client
    if _openai_client is None:
        import openai
        _openai_client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
    return _openai_client

def _get_gemini_model():
    global _gemini_model
    if _gemini_model is None:
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        _gemini_model = genai.GenerativeModel(settings.GEMINI_MODEL)
        print(f"✨ Gemini model initialized: {settings.GEMINI_MODEL}")
    return _gemini_model

def _get_local_model():
    global _local_model
    if _local_model is None:
        from sentence_transformers import SentenceTransformer
        print(f"Loading local embedding model: {settings.LOCAL_EMBED_MODEL}")
        _local_model = SentenceTransformer(settings.LOCAL_EMBED_MODEL)
    return _local_model

class LLMService:
    def __init__(self):
        self.offline_mode = settings.OFFLINE_RAG
        self.use_gemini = bool(settings.GEMINI_API_KEY)
        self.use_openai = bool(settings.OPENAI_API_KEY) and not self.use_gemini
        self.use_ollama = _check_ollama_available()
        
        # Print mode info
        print("📦 EMBEDDINGS: Always using local SentenceTransformers (fast & free)")
        
        if self.use_gemini:
            print("✨ LLM: Using Google Gemini for AI synthesis")
        elif self.use_openai:
            print("🤖 LLM: Using OpenAI for AI synthesis")
        elif self.use_ollama:
            print(f"🦙 LLM: Using Ollama ({settings.OLLAMA_MODEL}) for AI synthesis")
        else:
            print("⚠️ LLM: No AI synthesis configured (will return context only)")

    async def get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Always use local embeddings - fast, free, no API needed."""
        if not texts:
            return []
        return await self._get_local_embeddings(texts)
    
    async def _get_local_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using local SentenceTransformers model."""
        try:
            model = _get_local_model()
            embeddings = await asyncio.to_thread(model.encode, texts)
            return embeddings.tolist()
        except Exception as e:
            print(f"Error during local embedding: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to get local embeddings: {e}")
    
    async def _get_openai_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings using OpenAI API."""
        try:
            client = _get_openai_client()
            response = await asyncio.to_thread(
                client.embeddings.create, 
                input=texts, 
                model=settings.EMBEDDING_MODEL
            )
            return [embedding.embedding for embedding in response.data]
        except Exception as e:
            print(f"Error during OpenAI embedding: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to get embeddings: {e}")

    async def get_rag_answer(self, retrieved_context: str, user_query: str) -> str:
        """Get AI answer using available LLM service. Priority: Gemini > OpenAI > Ollama > offline."""
        if self.use_gemini:
            return await self._get_gemini_answer(retrieved_context, user_query)
        elif self.use_openai:
            return await self._get_openai_answer(retrieved_context, user_query)
        elif self.use_ollama:
            return await self._get_ollama_answer(retrieved_context, user_query)
        else:
            return self._offline_answer(retrieved_context, user_query)
    
    def _offline_answer(self, context: str, query: str) -> str:
        """No LLM available - return the context directly."""
        return f"**Relevant context found:**\n\n{context}\n\n---\n*No AI synthesis configured. Set GEMINI_API_KEY, OPENAI_API_KEY, or run Ollama for AI answers.*"
    
    async def _get_ollama_answer(self, retrieved_context: str, user_query: str) -> str:
        """Generate answer using local Ollama server."""
        prompt = f"""You are a helpful AI assistant analyzing documents. Use the provided document content to help the user.

You can:
- Answer questions based on the content
- Summarize information
- Create lists, tables, or structured data from the content
- Explain concepts found in the documents
- Help analyze or interpret the data

Document Content:
---
{retrieved_context}
---

User Request: "{user_query}"

Response:"""

        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{settings.OLLAMA_BASE_URL}/api/generate",
                    json={
                        "model": settings.OLLAMA_MODEL,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.1,
                            "num_predict": 500
                        }
                    },
                    timeout=60.0
                )
                result = response.json()
                return result.get("response", "").strip()
        except Exception as e:
            print(f"Error during Ollama completion: {e}")
            return f"Error connecting to Ollama: {e}. Make sure Ollama is running with `ollama serve`."
    
    async def _get_gemini_answer(self, retrieved_context: str, user_query: str) -> str:
        """Generate answer using Google Gemini."""
        prompt = f"""You are a helpful AI assistant analyzing documents. Use the provided document content to help the user.

You can:
- Answer questions based on the content
- Summarize information
- Create lists, tables, or structured data from the content
- Explain concepts found in the documents
- Help analyze or interpret the data

If asked to create something (like a diagram, chart, or summary), do your best using the available information.
Only say you cannot help if the request is completely unrelated to the document content.

Document Content:
---
{retrieved_context}
---

User Request: "{user_query}"

Response:"""

        try:
            model = _get_gemini_model()
            response = await asyncio.to_thread(
                model.generate_content,
                prompt,
                generation_config={
                    "temperature": 0.1,
                    "max_output_tokens": 500
                }
            )
            return response.text.strip()
        except Exception as e:
            print(f"Error during Gemini completion: {e}")
            raise HTTPException(status_code=500, detail=f"Error processing query with Gemini: {e}")
    
    async def _get_openai_answer(self, retrieved_context: str, user_query: str) -> str:
        """Generate answer using OpenAI."""
        system_prompt = (
            "You are a helpful AI assistant analyzing documents. Use the provided document content to help the user. "
            "You can answer questions, summarize, create structured data, explain concepts, and help analyze information. "
            "If asked to create something (like a summary or list), do your best using available information. "
            "Only say you cannot help if the request is completely unrelated to the document content."
        )
        structured_prompt = f"""Retrieved Document Chunks:
---
{retrieved_context}
---
User's Question: "{user_query}"""

        try:
            client = _get_openai_client()
            completion = await asyncio.to_thread(
                client.chat.completions.create,
                model=settings.CHAT_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": structured_prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            return completion.choices[0].message.content.strip()
        except Exception as e:
            print(f"Error during chat completion: {e}")
            raise HTTPException(status_code=500, detail=f"Error processing query: {e}")

    async def get_enterprise_search_answer(self, context_with_citations: str, user_query: str) -> str:
        """Generate answer with inline citations."""
        if self.offline_mode and not self.use_gemini:
            return self._offline_answer(context_with_citations, user_query)
        
        if self.use_gemini:
            return await self._get_gemini_search_answer(context_with_citations, user_query)
        
        return await self._get_openai_search_answer(context_with_citations, user_query)
    
    async def _get_gemini_search_answer(self, context_with_citations: str, user_query: str) -> str:
        """Generate enterprise search answer with Gemini."""
        prompt = f"""You are an enterprise search assistant. Answer the user's question using ONLY the provided sources.
IMPORTANT: Cite your sources using inline citations like [1], [2], etc.
Each citation number corresponds to the source number in the context.
If the answer is not found in the sources, say so clearly. Be concise.

Sources:
{context_with_citations}

Question: {user_query}

Answer with inline citations:"""

        try:
            model = _get_gemini_model()
            response = await asyncio.to_thread(
                model.generate_content,
                prompt,
                generation_config={
                    "temperature": 0.1,
                    "max_output_tokens": 500
                }
            )
            return response.text.strip()
        except Exception as e:
            print(f"Error during Gemini enterprise search: {e}")
            raise HTTPException(status_code=500, detail=f"Error processing search with Gemini: {e}")
    
    async def _get_openai_search_answer(self, context_with_citations: str, user_query: str) -> str:
        """Generate enterprise search answer with OpenAI."""
        system_prompt = (
            "You are an enterprise search assistant. Answer the user's question using ONLY the provided sources. "
            "IMPORTANT: Cite your sources using inline citations like [1], [2], etc. "
            "Each citation number corresponds to the source number in the context. "
            "If the answer is not found in the sources, say so clearly. Be concise."
        )
        structured_prompt = f"""Sources:
{context_with_citations}

Question: {user_query}

Answer with inline citations:"""

        try:
            client = _get_openai_client()
            completion = await asyncio.to_thread(
                client.chat.completions.create,
                model=settings.CHAT_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": structured_prompt}
                ],
                temperature=0.1,
                max_tokens=500
            )
            return completion.choices[0].message.content.strip()
        except Exception as e:
            print(f"Error during enterprise search completion: {e}")
            raise HTTPException(status_code=500, detail=f"Error processing search: {e}")

    async def get_followup_questions(self, context: str, user_query: str, answer: str) -> List[str]:
        """Generate follow-up questions. Uses available LLM or returns empty."""
        # No LLM available = no suggestions
        if not self.use_gemini and not self.use_openai and not self.use_ollama:
            return []
        
        prompt = f"""Based on this Q&A about a document, suggest exactly 3 follow-up questions the user might want to ask.
Keep questions short (under 10 words each), specific, and directly related to the topic.

Question asked: "{user_query}"
Answer given: "{answer[:500]}..."

Return ONLY the 3 questions, one per line, no numbering or bullets:"""

        try:
            if self.use_gemini:
                model = _get_gemini_model()
                response = await asyncio.to_thread(
                    model.generate_content,
                    prompt,
                    generation_config={
                        "temperature": 0.7,
                        "max_output_tokens": 150
                    }
                )
                raw_text = response.text.strip()
            elif self.use_openai:
                client = _get_openai_client()
                completion = await asyncio.to_thread(
                    client.chat.completions.create,
                    model=settings.CHAT_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=150
                )
                raw_text = completion.choices[0].message.content.strip()
            elif self.use_ollama:
                import httpx
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        f"{settings.OLLAMA_BASE_URL}/api/generate",
                        json={
                            "model": settings.OLLAMA_MODEL,
                            "prompt": prompt,
                            "stream": False,
                            "options": {"temperature": 0.7, "num_predict": 150}
                        },
                        timeout=30.0
                    )
                    raw_text = response.json().get("response", "").strip()
            else:
                return []
            
            # Parse the questions (one per line)
            questions = [q.strip() for q in raw_text.split('\n') if q.strip()]
            # Clean up any numbering/bullets
            cleaned = []
            for q in questions[:3]:
                q = q.lstrip('0123456789.-) ')
                if q and len(q) > 5:
                    cleaned.append(q)
            return cleaned
        except Exception as e:
            print(f"Error generating follow-up questions: {e}")
            return []  # Don't fail the request, just return empty

llm_service = LLMService()
