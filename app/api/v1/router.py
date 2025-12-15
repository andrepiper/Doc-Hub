from fastapi import APIRouter
from app.api.v1.endpoints import documents, agent, search, connectors, sync

api_router = APIRouter()
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(agent.router, tags=["agent"]) 
api_router.include_router(search.router, prefix="/search", tags=["search"])
api_router.include_router(connectors.router, prefix="/connectors", tags=["connectors"])
api_router.include_router(sync.router, prefix="/sync", tags=["sync"])
