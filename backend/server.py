from fastapi import FastAPI, APIRouter, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from enum import Enum
from passlib.context import CryptContext
import jwt
from email_validator import validate_email, EmailNotValidError


ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Security
SECRET_KEY = os.environ.get('SECRET_KEY', 'your-secret-key-here')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30 * 24 * 60  # 30 days

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Enums for better organization
class TaskPriority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class TaskCategory(str, Enum):
    personal = "personal"
    work = "work"
    shopping = "shopping"
    health = "health"
    other = "other"


class TaskType(str, Enum):
    one_time = "one_time"
    regular = "regular"


class TaskMode(str, Enum):
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"


# User Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    hashed_password: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: str
    email: str


# Task Models
class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    description: Optional[str] = ""
    completed: bool = False  # Overall completion (true if ALL days completed)
    completed_days: List[str] = Field(default_factory=list)  # ["monday", "wednesday"] - days marked as done
    priority: TaskPriority = TaskPriority.medium
    category: TaskCategory = TaskCategory.personal
    task_type: TaskType = TaskType.one_time
    days_of_week: List[str] = Field(default_factory=list)  # ["monday", "wednesday", "friday"]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    week_year: str = Field(default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-W%U"))


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    priority: TaskPriority = TaskPriority.medium
    category: TaskCategory = TaskCategory.personal
    task_type: TaskType = TaskType.one_time
    days_of_week: List[str] = Field(default_factory=list)


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    completed: Optional[bool] = None
    priority: Optional[TaskPriority] = None
    category: Optional[TaskCategory] = None
    task_type: Optional[TaskType] = None
    days_of_week: Optional[List[str]] = None


# Helper function to prepare data for MongoDB
def prepare_for_mongo(data):
    if isinstance(data, dict):
        result = data.copy()
        for key, value in result.items():
            if isinstance(value, datetime):
                result[key] = value.isoformat()
        return result
    return data


def parse_from_mongo(item):
    if isinstance(item, dict):
        result = item.copy()
        for key, value in result.items():
            if key in ['created_at', 'updated_at'] and isinstance(value, str):
                try:
                    result[key] = datetime.fromisoformat(value.replace('Z', '+00:00'))
                except:
                    result[key] = datetime.now(timezone.utc)
        return result
    return item


# Authentication helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password):
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.PyJWTError:
        raise credentials_exception
    
    user = await db.users.find_one({"id": user_id})
    if user is None:
        raise credentials_exception
    return User(**parse_from_mongo(user))


def get_week_year(date: datetime) -> str:
    """Get week-year string for task organization"""
    return date.strftime("%Y-W%U")


def get_current_day_name():
    """Get current day name in lowercase"""
    return datetime.now(timezone.utc).strftime("%A").lower()


async def create_recurring_tasks():
    """Create recurring tasks for the new week"""
    current_week = get_week_year(datetime.now(timezone.utc))
    
    # Find all regular tasks from previous weeks that haven't been created for current week
    regular_tasks = await db.tasks.find({
        "task_type": "regular",
        "week_year": {"$ne": current_week}
    }).to_list(1000)
    
    for task in regular_tasks:
        # Check if this task already exists for current week
        existing = await db.tasks.find_one({
            "user_id": task["user_id"],
            "title": task["title"],
            "week_year": current_week,
            "task_type": "regular"
        })
        
        if not existing:
            # Create new task for current week with same days
            new_task = Task(
                user_id=task["user_id"],
                title=task["title"],
                description=task["description"],
                priority=task["priority"],
                category=task["category"],
                task_type="regular",
                days_of_week=task.get("days_of_week", []),
                week_year=current_week
            )
            await db.tasks.insert_one(prepare_for_mongo(new_task.dict()))


# API Routes
@api_router.get("/")
async def root():
    return {"message": "Todo App API with Authentication"}


# Authentication Routes
@api_router.post("/auth/register", response_model=Token)
async def register(user_data: UserCreate):
    # Check if user already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )
    
    # Create new user
    hashed_password = get_password_hash(user_data.password)
    user = User(email=user_data.email, hashed_password=hashed_password)
    user_dict = prepare_for_mongo(user.dict())
    await db.users.insert_one(user_dict)
    
    # Create access token
    access_token = create_access_token(data={"sub": user.id})
    return Token(
        access_token=access_token,
        token_type="bearer",
        user_id=user.id,
        email=user.email
    )


@api_router.post("/auth/login", response_model=Token)
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email})
    if not user or not verify_password(user_data.password, user["hashed_password"]):
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password"
        )
    
    user_obj = User(**parse_from_mongo(user))
    access_token = create_access_token(data={"sub": user_obj.id})
    return Token(
        access_token=access_token,
        token_type="bearer", 
        user_id=user_obj.id,
        email=user_obj.email
    )


@api_router.get("/auth/me", response_model=User)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


# Task Routes
@api_router.post("/tasks", response_model=Task)
async def create_task(task_data: TaskCreate, current_user: User = Depends(get_current_user)):
    # Create recurring tasks for new week if needed
    await create_recurring_tasks()
    
    task = Task(
        user_id=current_user.id,
        **task_data.dict(),
        week_year=get_week_year(datetime.now(timezone.utc))
    )
    task_dict = prepare_for_mongo(task.dict())
    await db.tasks.insert_one(task_dict)
    return task


@api_router.get("/tasks", response_model=List[Task])
async def get_tasks(
    mode: Optional[TaskMode] = None,
    completed: Optional[bool] = None,
    priority: Optional[TaskPriority] = None,
    category: Optional[TaskCategory] = None,
    current_user: User = Depends(get_current_user)
):
    # Create recurring tasks for new week if needed
    await create_recurring_tasks()
    
    query = {"user_id": current_user.id}
    
    # Add date-based filtering based on mode
    now = datetime.now(timezone.utc)
    current_day = get_current_day_name()
    current_week = get_week_year(now)
    
    if mode == TaskMode.daily:
        # Tasks for today's day of the week
        query["days_of_week"] = current_day
        query["week_year"] = current_week
    elif mode == TaskMode.weekly:
        # Tasks for current week
        query["week_year"] = current_week
    
    # Add other filters
    if completed is not None:
        query["completed"] = completed
    if priority is not None:
        query["priority"] = priority
    if category is not None:
        query["category"] = category
    
    tasks = await db.tasks.find(query).sort("created_at", -1).to_list(1000)
    return [Task(**parse_from_mongo(task)) for task in tasks]


@api_router.get("/tasks/weekly-organized")
async def get_weekly_organized_tasks(current_user: User = Depends(get_current_user)):
    """Get tasks organized by days of the week"""
    # Create recurring tasks for new week if needed
    await create_recurring_tasks()
    
    current_week = get_week_year(datetime.now(timezone.utc))
    query = {"user_id": current_user.id, "week_year": current_week}
    
    tasks = await db.tasks.find(query).to_list(1000)
    
    # Organize tasks by day
    days_order = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    organized_tasks = {day: [] for day in days_order}
    
    for task in tasks:
        task_obj = Task(**parse_from_mongo(task))
        for day in task_obj.days_of_week:
            if day in organized_tasks:
                organized_tasks[day].append(task_obj)
    
    return {
        "week_year": current_week,
        "days": organized_tasks
    }


@api_router.get("/tasks/{task_id}", response_model=Task)
async def get_task(task_id: str, current_user: User = Depends(get_current_user)):
    task = await db.tasks.find_one({"id": task_id, "user_id": current_user.id})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return Task(**parse_from_mongo(task))


@api_router.put("/tasks/{task_id}", response_model=Task)
async def update_task(task_id: str, task_update: TaskUpdate, current_user: User = Depends(get_current_user)):
    # Get existing task
    existing_task = await db.tasks.find_one({"id": task_id, "user_id": current_user.id})
    if not existing_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Update only provided fields
    update_data = {k: v for k, v in task_update.dict().items() if v is not None}
    if update_data:
        update_data["updated_at"] = datetime.now(timezone.utc)
        update_data = prepare_for_mongo(update_data)
        await db.tasks.update_one({"id": task_id, "user_id": current_user.id}, {"$set": update_data})
    
    # Return updated task
    updated_task = await db.tasks.find_one({"id": task_id, "user_id": current_user.id})
    return Task(**parse_from_mongo(updated_task))


@api_router.delete("/tasks/{task_id}")
async def delete_task(task_id: str, current_user: User = Depends(get_current_user)):
    result = await db.tasks.delete_one({"id": task_id, "user_id": current_user.id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": "Task deleted successfully"}


@api_router.post("/tasks/{task_id}/toggle")
async def toggle_task_completion(task_id: str, current_user: User = Depends(get_current_user)):
    task = await db.tasks.find_one({"id": task_id, "user_id": current_user.id})
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    new_completed = not task["completed"]
    update_data = {
        "completed": new_completed,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.tasks.update_one(
        {"id": task_id, "user_id": current_user.id}, 
        {"$set": update_data}
    )
    updated_task = await db.tasks.find_one({"id": task_id, "user_id": current_user.id})
    return Task(**parse_from_mongo(updated_task))


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()