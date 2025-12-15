"""
Background Scheduler Service for periodic connector sync.
Uses APScheduler for lightweight, in-process scheduling.
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from typing import Dict, Optional, Callable, Any
from datetime import datetime
import uuid

class SchedulerService:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self.jobs: Dict[str, Dict[str, Any]] = {}  # job_id -> job metadata
        self._started = False
    
    def start(self):
        if not self._started:
            self.scheduler.start()
            self._started = True
            print("Background scheduler started.")
    
    def shutdown(self):
        if self._started:
            self.scheduler.shutdown()
            self._started = False
    
    def add_interval_job(
        self,
        func: Callable,
        hours: int = 0,
        minutes: int = 0,
        seconds: int = 0,
        job_name: str = None,
        **kwargs
    ) -> str:
        """Add a job that runs at fixed intervals."""
        job_id = str(uuid.uuid4())
        
        trigger = IntervalTrigger(hours=hours, minutes=minutes, seconds=seconds)
        
        self.scheduler.add_job(
            func,
            trigger,
            id=job_id,
            kwargs=kwargs,
            replace_existing=True
        )
        
        self.jobs[job_id] = {
            "name": job_name or func.__name__,
            "type": "interval",
            "interval": f"{hours}h {minutes}m {seconds}s",
            "created_at": datetime.utcnow().isoformat(),
            "kwargs": kwargs
        }
        
        return job_id
    
    def add_cron_job(
        self,
        func: Callable,
        cron_expression: str,
        job_name: str = None,
        **kwargs
    ) -> str:
        """Add a job that runs on a cron schedule."""
        job_id = str(uuid.uuid4())
        
        # Parse cron expression (minute hour day month day_of_week)
        parts = cron_expression.split()
        trigger = CronTrigger(
            minute=parts[0] if len(parts) > 0 else '*',
            hour=parts[1] if len(parts) > 1 else '*',
            day=parts[2] if len(parts) > 2 else '*',
            month=parts[3] if len(parts) > 3 else '*',
            day_of_week=parts[4] if len(parts) > 4 else '*'
        )
        
        self.scheduler.add_job(
            func,
            trigger,
            id=job_id,
            kwargs=kwargs,
            replace_existing=True
        )
        
        self.jobs[job_id] = {
            "name": job_name or func.__name__,
            "type": "cron",
            "cron": cron_expression,
            "created_at": datetime.utcnow().isoformat(),
            "kwargs": kwargs
        }
        
        return job_id
    
    def remove_job(self, job_id: str) -> bool:
        if job_id in self.jobs:
            try:
                self.scheduler.remove_job(job_id)
            except Exception:
                pass
            del self.jobs[job_id]
            return True
        return False
    
    def list_jobs(self) -> Dict[str, Dict[str, Any]]:
        return self.jobs.copy()
    
    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        return self.jobs.get(job_id)

scheduler_service = SchedulerService()
