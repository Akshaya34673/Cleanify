import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://akshayabatharaju:Akshaya2006@cluster1.m3yjclv.mongodb.net/data_cleaning_db?retryWrites=true&w=majority&appName=Cluster1")
    DATABASE_NAME = "data_cleaning_db"
    ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB limit