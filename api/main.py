from contextlib import asynccontextmanager
from urllib.parse import urlparse
from fastapi import FastAPI
from arq import create_pool
from arq.connections import RedisSettings

from core.db_postgres import engine, Base
from api.routes import scrape, data
from core.config import settings 

@asynccontextmanager
async def lifespan(app: FastAPI): 
    print("Initializing DB tables") 
    async with engine.begin() as conn: 
        await conn.run_sync(Base.metadata.create_all)
    
    print("Initializing ARQ Redis Connection Pool...")
    
    parsed_redis = urlparse(settings.REDIS_URL)
    redis_host = parsed_redis.hostname
    redis_port = parsed_redis.port
    
    app.state.arq_pool = await create_pool(RedisSettings(host=redis_host, port=redis_port))
    yield # yielding control back to FastAPI to run the app 
    
    print("Shutting down the application and cleaning up resources") 
    await app.state.arq_pool.close() 
    await engine.dispose() # closing the db engines conns 
     
    
app = FastAPI(
    title=settings.PROJECT_NAME, 
    description="Distributed web scraping API",
    version="1.0.0",
    lifespan=lifespan, 
)

app.include_router(scrape.router, prefix="/api/v1")
app.include_router(data.router, prefix="/api/v1")

@app.get("/health") 
def health_check(): 
    return {"status": "healthy", "env": settings.ENVIRONMENT}