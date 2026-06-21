from pydantic import BaseModel, Field, HttpUrl
from typing import List 
from uuid import UUID 

# payload sent by the client to start a job 
class ScrapeRequest(BaseModel): 
    target_domain: str = Field(..., description="e.g., amazon.com") 
    urls: List[HttpUrl] = Field(..., min_length=1, max_length=1000, description="List of URLs to scrape")
    
# immediate response given back to the client 
class JobResponse(BaseModel): 
    job_id: UUID 
    message: str 
    total_urls: int 
    
# status updates 
class JobStatusResponse(BaseModel): 
    job_id: UUID 
    target_domain: str 
    status: str 
    total_urls: int 
    completed_urls: int 
    failed_urls: int 