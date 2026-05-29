import os
import time
import json
import logging
from sqlalchemy import create_engine, Column, Integer, String, Text
from sqlalchemy.orm import sessionmaker, declarative_base
import redis

# Setup
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/mydb")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# Log table to store background task results
class WorkerLog(Base):
    __tablename__ = "worker_logs"
    id = Column(Integer, primary_key=True)
    message = Column(Text)

Base.metadata.create_all(bind=engine)
redis_client = redis.Redis(host=REDIS_HOST, port=6379, db=0, decode_responses=True)

def process_tasks():
    logger.info("Worker started. Waiting for jobs...")
    while True:
        # RPOP: Pull a job from the right side of the "background_jobs" list
        # timeout=5 means it waits 5 seconds for a job before looping again (prevents CPU spike)
        job = redis_client.brpop("background_jobs", timeout=5)
        
        if job:
            _, data = job
            task = json.loads(data)
            logger.info(f"Processing task: {task['task']} for User: {task['email']}")
            
            # Simulate heavy work (like sending an email)
            time.sleep(2) 
            
            # Record the completion in Postgres
            db = SessionLocal()
            log_entry = WorkerLog(message=f"Successfully processed {task['task']} for {task['email']}")
            db.add(log_entry)
            db.commit()
            db.close()
            logger.info("Task completed and logged to DB.")

if __name__ == "__main__":
    process_tasks()