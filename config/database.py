import os
from pymongo import MongoClient
from loguru import logger
from dotenv import load_dotenv

load_dotenv()

class DatabaseConfig:
    def __init__(self):
        self.mongo_url = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
        self.database_name = os.getenv("DATABASE_NAME", "tawa_workflow_system")
        self.client = None
        self.db = None
    
    def connect(self):
        try:
            self.client = MongoClient(self.mongo_url)
            self.db = self.client[self.database_name]
            self.client.admin.command('ping')
            logger.info(f"Successfully connected to MongoDB: {self.database_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            return False
    
    def get_collection(self, collection_name):
        if self.db is None:
            self.connect()
        return self.db[collection_name]
    
    def close(self):
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")

db_config = DatabaseConfig() 