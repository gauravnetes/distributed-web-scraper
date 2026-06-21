from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorDatabase 
from typing import List, Optional 
from core.db_mongo import get_mongo_db 

router = APIRouter(prefix="/data", tags=["Data Delivery"])

@router.get("/job/{job_id}")
async def get_scraped_data_by_job(
    job_id: str, 
    skip: int = Query(0, description="Pagination: Items to skip"), 
    limit: int = Query(50, le=500, description="Pagination: Max items to return"),
    db: AsyncIOMotorDatabase = Depends(get_mongo_db)
): 
    collection = db["scraped_products"]
    
    cursor = collection.find({"job_id": job_id}).skip(skip).limit(limit)
    documents = await cursor.to_list(length=limit) 
    
    if not documents: 
        raise HTTPException(status_code=404, detail="No data found for this Job ID") 
    
    
    for doc in documents: 
        doc["_id"] = str(doc["_id"]) 
        
    return {
        "job_id": job_id, 
        "returned_count": len(documents), 
        "data": documents
    }
    
@router.get("/task/{task_id}")
async def get_single_scraped_item(
    task_id: str, 
    db: AsyncIOMotorDatabase = Depends(get_mongo_db)
): 
    collection = db["scraped_products"] 
    document = await collection.find_one({"task_id": task_id}) 
    
    if not document: 
        raise HTTPException(status_code=404, detail="Task payload not found") 
    
    document["_id"] = str(document["_id"])
    return document 