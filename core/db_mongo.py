from motor.motor_asyncio import AsyncIOMotorClient
from core.config import settings

# RAW_URI = "mongodb://mongo_admin:mongosecretpassword@127.0.0.1:27017/?authSource=admin"

mongo_client = AsyncIOMotorClient(settings.MONGO_URI, authSource="admin")
mongo_db = mongo_client[settings.MONGO_DB]

def get_mongo_db(): 
    return mongo_db 


# Asncrhronous I/O (AsyncIOMotorClient): 
# insted of standard pymongo setup. Using Motor for the async setup for scraping ensures when we'll write a huge chunk of JSON payload to MongoDB server can still answer other HTTP requests while waitnig for the DB to ack the writes 
# no need of complex session factories. mongo_client automatically handles its own conn pools 