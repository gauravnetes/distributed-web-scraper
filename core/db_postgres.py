from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base 
from core.config import settings

engine = create_async_engine(
    settings.DATABASE_URL, 
    pool_pre_ping=True, # ensuring the db is up through a tiny ping  
    pool_size=10, # pool of 10 persistant conn 
    max_overflow=20, # temporary overflow, creation of upto 20 more conn 
)

AsyncSesionLocal = async_sessionmaker(
    bind=engine, 
    class_=AsyncSession, 
    expire_on_commit=False, 
    autoflush=False, 
)

# autocommit deprecated 

Base = declarative_base()

async def get_db(): 
    async with AsyncSesionLocal() as db:
        try: 
            yield db # yields the active session to the route logic 
        finally:
            db.close()