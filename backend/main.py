import os
import json
import logging
from fastapi import FastAPI, Request, Depends, HTTPException
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, Session, declarative_base
import redis

# --- 1. SETUP LOGGING ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- 2. SETUP CONNECTIONS (Using Environment Variables for Docker) ---
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/mydb")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")

# Database Setup
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Redis Setup
redis_client = redis.Redis(host=REDIS_HOST, port=6379, db=0, decode_responses=True)

# --- 3. DATABASE MODEL ---
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    email = Column(String, unique=True, index=True)

# Create tables (In production, use migration tools like Alembic)
Base.metadata.create_all(bind=engine)

# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- 4. START API ---
app = FastAPI()

# Request Logging Middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"Incoming request: {request.method} {request.url}")
    response = await call_next(request)
    logger.info(f"Response status: {response.status_code}")
    return response

# --- 5. ENDPOINTS ---

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/users")
def get_users(db: Session = Depends(get_db)):
    # STEP A: Check Redis Cache First
    cached_users = redis_client.get("users_list")
    if cached_users:
        logger.info("Cache HIT: Returning users from Redis")
        return json.loads(cached_users)

    # STEP B: Cache Miss - Get from Database
    logger.info("Cache MISS: Fetching users from Database")
    users = db.query(User).all()
    user_list = [{"id": u.id, "name": u.name, "email": u.email} for u in users]
    
    # STEP C: Save to Redis Cache for next time (expires in 60 seconds)
    redis_client.setex("users_list", 60, json.dumps(user_list))
    
    return user_list

@app.post("/users", status_code=201)
def create_user(name: str, email: str, db: Session = Depends(get_db)):
    # STEP A: Save to Database
    db_user = User(name=name, email=email)
    db.add(db_user)
    try:
        db.commit()
        db.refresh(db_user)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email already registered")

    # STEP B: Invalidate (clear) the Redis cache so GET /users fetches new data
    redis_client.delete("users_list")
    logger.info("Cache CLEARED: New user added")

    # STEP C: Send a job to the Redis Queue for the Worker Service
    job_data = {"task": "send_welcome_email", "user_id": db_user.id, "email": db_user.email}
    redis_client.lpush("background_jobs", json.dumps(job_data))
    logger.info(f"Job PUSHED to queue: {job_data}")

    return {"message": "User created successfully", "user": {"id": db_user.id, "name": db_user.name}}