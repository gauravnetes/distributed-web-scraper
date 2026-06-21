from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from uuid import UUID

from core.db_postgres import get_db
from models.sql_models import ScrapeJob, ScrapeTask, JobStatus
from api.schemas import ScrapeRequest, JobResponse, JobStatusResponse


router = APIRouter(prefix="/scrape", tags=["Scraping Operations"]) 

@router.post("/dispatch", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
async def dispatch_scrape_job(req: ScrapeRequest, request: Request, db: AsyncSession = Depends(get_db)): 
    
    # Ingests URLs, creates a Job and Tasks in Postgres, dispatches them to Redis 
    new_job = ScrapeJob(
        target_domain = req.target_domain, 
        total_urls = len(req.urls) 
    )
    
    db.add(new_job)
    await db.commit() 
    await db.refresh(new_job) 
    
    # child tasks creation 
    tasks_to_insert = [] 
    for url in req.urls: 
        new_task = ScrapeTask(
            job_id = new_job.id, 
            url = str(url),
            status = "PENDING" 
        )
        tasks_to_insert.append(new_task) 
        
    # bulk insert for faster operation instead of 1 by 1 addition 
    db.add_all(tasks_to_insert) 
    await db.commit() 
    
    arq_pool = request.app.state.arq_pool 
    for task in tasks_to_insert: 
        await arq_pool.enqueue_job("execute_scrape_task", str(task.id)) 
            
    return JobResponse(
        job_id=new_job.id, 
        message="Scrape Job Successfully dispatched to the execution queue",
        total_urls=new_job.total_urls 
    )
    
@router.get("/status/{job_id}", response_model=JobStatusResponse) 
async def get_job_status(job_id: UUID, db: AsyncSession = Depends(get_db)): 
    
    job = (await db.execute(select(ScrapeJob).filter(ScrapeJob.id == job_id))).scalar_one_or_none()
    
    if not job: 
        raise HTTPException(status_code=404, detail="Job Not Found") 
    
    
    # child tasks status aggregation 
    tasks_res = await db.execute(select(ScrapeTask).filter(ScrapeTask.job_id == job_id))
    tasks = tasks_res.scalars().all()
    
    completed = sum(1 for t in tasks if t.status == "SUCCESS")
    failed = sum(1 for t in tasks if t.status == "FAILED")
    
    if (completed + failed) == job.total_urls and job.status != JobStatus.COMPLETED: 
        job.status = JobStatus.COMPLETED 
        await db.commit() 
        
    return JobStatusResponse(
        job_id=job.id, 
        target_domain = job.target_domain, 
        status = job.status, 
        total_urls = job.total_urls, 
        completed_urls = completed, 
        failed_urls = failed  
    )
    