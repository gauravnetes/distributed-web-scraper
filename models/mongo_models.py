from typing import Any, Dict, Optional
from pydantic import BaseModel, Field
from datetime import datetime, timezone 

# data extracted from a target website 
class ScrapedProduct(BaseModel): 
    job_id: str = Field(..., description="UUID of the parent scrape job")
    task_id: str = Field(..., description="UUID of the specific URL Task")
    worker_id: Optional[str] = Field(None, description="The celery worker that scraped this product")
    
    domain: str = Field(..., description="e.g., amazon.com")
    url: str 
    
    # Dict[str, Any] -> allows to store various structures in different product categories 
    # OPTIMIZATION CONSIDERATION
    extracted_data: Dict[str, Any] = Field(..., description="The raw scraped JSON/attributes")
    
    raw_html: Optional[str] = Field(None, description="RAW DOM Dump for debugging") 
    
    scraped_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc)) 
    
    class Config: 
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }