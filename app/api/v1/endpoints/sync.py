"""
Sync API endpoints for managing scheduled sync jobs.
"""
from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum

from app.services.scheduler import scheduler_service
from app.services.sync_service import sync_service, SyncConfig
from app.connectors.s3 import S3Connector
from app.connectors.confluence import ConfluenceConnector
from app.connectors.sharepoint import SharePointConnector
from app.connectors.gdrive import GoogleDriveConnector

router = APIRouter()

class ConnectorType(str, Enum):
    s3 = "s3"
    confluence = "confluence"
    sharepoint = "sharepoint"
    gdrive = "gdrive"

class ScheduleType(str, Enum):
    interval = "interval"
    cron = "cron"

class CreateSyncJobRequest(BaseModel):
    name: str = Field(..., description="Human-readable name for this sync job")
    connector_type: ConnectorType
    connector_config: Dict[str, Any] = Field(..., description="Connector-specific configuration")
    path: Optional[str] = Field(None, description="Optional path/folder to sync")
    schedule_type: ScheduleType
    interval_hours: Optional[int] = Field(None, description="For interval: hours between syncs")
    interval_minutes: Optional[int] = Field(None, description="For interval: minutes between syncs")
    cron_expression: Optional[str] = Field(None, description="For cron: cron expression (min hour day month dow)")

class SyncJobResponse(BaseModel):
    job_id: str
    config_id: str
    message: str

class SyncJobInfo(BaseModel):
    job_id: str
    name: str
    schedule_type: str
    schedule: str
    created_at: str
    connector_type: str

class SyncJobListResponse(BaseModel):
    jobs: List[SyncJobInfo]

async def _run_sync_job(config_id: str):
    """Background job function to run a sync."""
    config = sync_service.sync_configs.get(config_id)
    if not config:
        print(f"Sync config {config_id} not found")
        return
    
    # Create connector based on config
    connector = None
    try:
        if config.connector_type == "s3":
            connector = S3Connector(**config.connector_config)
        elif config.connector_type == "confluence":
            connector = ConfluenceConnector(**config.connector_config)
        elif config.connector_type == "sharepoint":
            connector = SharePointConnector(**config.connector_config)
        elif config.connector_type == "gdrive":
            connector = GoogleDriveConnector(**config.connector_config)
        
        if connector:
            stats = await sync_service.sync_connector(connector, config.path, config_id)
            print(f"Sync completed for {config_id}: {stats}")
            
            if hasattr(connector, 'close'):
                await connector.close()
    except Exception as e:
        print(f"Sync job error for {config_id}: {e}")

@router.post("/jobs", response_model=SyncJobResponse)
async def create_sync_job(request: CreateSyncJobRequest = Body(...)):
    """Create a scheduled sync job."""
    
    # Register sync configuration
    config_id = sync_service.register_sync(
        connector_type=request.connector_type.value,
        connector_config=request.connector_config,
        path=request.path
    )
    
    # Schedule the job
    if request.schedule_type == ScheduleType.interval:
        if not request.interval_hours and not request.interval_minutes:
            raise HTTPException(status_code=400, detail="interval_hours or interval_minutes required for interval schedule")
        
        job_id = scheduler_service.add_interval_job(
            func=_run_sync_job,
            hours=request.interval_hours or 0,
            minutes=request.interval_minutes or 0,
            job_name=request.name,
            config_id=config_id
        )
    else:  # cron
        if not request.cron_expression:
            raise HTTPException(status_code=400, detail="cron_expression required for cron schedule")
        
        job_id = scheduler_service.add_cron_job(
            func=_run_sync_job,
            cron_expression=request.cron_expression,
            job_name=request.name,
            config_id=config_id
        )
    
    return SyncJobResponse(
        job_id=job_id,
        config_id=config_id,
        message=f"Sync job '{request.name}' created successfully"
    )

@router.get("/jobs", response_model=SyncJobListResponse)
async def list_sync_jobs():
    """List all scheduled sync jobs."""
    jobs = scheduler_service.list_jobs()
    
    job_infos = []
    for job_id, job_data in jobs.items():
        job_infos.append(SyncJobInfo(
            job_id=job_id,
            name=job_data["name"],
            schedule_type=job_data["type"],
            schedule=job_data.get("interval") or job_data.get("cron", ""),
            created_at=job_data["created_at"],
            connector_type=sync_service.sync_configs.get(job_data["kwargs"].get("config_id"), {}).connector_type if job_data["kwargs"].get("config_id") else "unknown"
        ))
    
    return SyncJobListResponse(jobs=job_infos)

@router.delete("/jobs/{job_id}")
async def delete_sync_job(job_id: str):
    """Delete a scheduled sync job."""
    if scheduler_service.remove_job(job_id):
        return {"message": f"Job {job_id} deleted"}
    raise HTTPException(status_code=404, detail="Job not found")

@router.post("/jobs/{job_id}/run")
async def run_sync_job_now(job_id: str):
    """Manually trigger a sync job."""
    job = scheduler_service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    config_id = job["kwargs"].get("config_id")
    if not config_id:
        raise HTTPException(status_code=400, detail="Job has no config_id")
    
    await _run_sync_job(config_id)
    return {"message": f"Sync job {job_id} triggered"}

@router.get("/history")
async def get_sync_history():
    """Get sync history."""
    return {"history": sync_service.sync_history[-20:]}  # Last 20 entries
