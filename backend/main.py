from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
from pymongo import MongoClient
from datetime import datetime, timedelta, timezone
from typing import Optional
from bson import ObjectId
from pydantic import BaseModel
import scraper

# Load env variables
load_dotenv()

app = FastAPI(title="Expose++ API")

# Enable CORS for the Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000", 
        "http://localhost:3001", 
        "http://localhost:3002",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
        "http://127.0.0.1:3002"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup MongoDB
MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)
db = client.expose_db
issues_collection = db.issues
users_collection = db.users

# Models
class User(BaseModel):
    email: str
    subscription_type: str = "free" # "free" or "premium"

class LoginRequest(BaseModel):
    email: str

@app.get("/")
def read_root():
    return {"status": "Expose++ API is running."}

@app.get("/api/test-db")
def test_db():
    try:
        client.admin.command('ping')
        return {"status": "MongoDB connection successful"}
    except Exception as e:
        return {"status": "MongoDB connection failed", "error": str(e)}

@app.post("/api/auth/login")
def login(request: LoginRequest):
    user = users_collection.find_one({"email": request.email})
    if not user:
        # Create new user if not exists
        new_user = {
            "email": request.email,
            "subscription_type": "free",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        result = users_collection.insert_one(new_user)
        user = new_user
        user["_id"] = str(result.inserted_id)
    else:
        user["_id"] = str(user["_id"])
    
    return {"user": user}

@app.post("/api/user/upgrade")
def upgrade_user(email: str):
    result = users_collection.update_one(
        {"email": email},
        {"$set": {"subscription_type": "premium"}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"status": "success", "message": "Upgraded to Premium"}

@app.get("/api/issues")
def get_issues(
    background_tasks: BackgroundTasks,
    region: Optional[str] = None,
    time_range: Optional[str] = "all", # '7d', '30d', '1y', 'all'
    sort_by: Optional[str] = "severity_desc", # 'severity_desc', 'date_desc', 'upvotes_desc'
    topic: Optional[str] = None,
    user_email: Optional[str] = None
):
    query = {}
    
    # Region filter
    if region and region.lower() != "global":
        query["region"] = {"$regex": f"^{region}$", "$options": "i"}
        
        # Real-time scraping logic for Premium users
        if user_email:
            user = users_collection.find_one({"email": user_email})
            if user and user.get("subscription_type") == "premium":
                # Check if we have recent results (last 1 hour)
                one_hour_ago = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
                recent_issue = issues_collection.find_one({
                    "region": {"$regex": f"^{region}$", "$options": "i"},
                    "scraped_at": {"$gte": one_hour_ago}
                })
                
                if not recent_issue:
                    # Trigger background scrape
                    background_tasks.add_task(scraper.fetch_news_for_region, region, ["problem", "complaint", "crisis", "accident", "shortage"])

    # Topic filter
    if topic:
        query["analysis.core_topic"] = {"$regex": f"^{topic}$", "$options": "i"}
        
    # Time filter
    if time_range != "all":
        now = datetime.now(timezone.utc)
        if time_range == "7d":
            past = now - timedelta(days=7)
        elif time_range == "30d":
            past = now - timedelta(days=30)
        elif time_range == "1y":
            past = now - timedelta(days=365)
        else:
            past = None
            
        if past:
            query["scraped_at"] = {"$gte": past.isoformat()}
            
    # Sorting logic
    sort_config = []
    if sort_by == "severity_desc":
        sort_config.append(("analysis.problem_rate", -1))
        sort_config.append(("scraped_at", -1))
    elif sort_by == "date_desc":
        sort_config.append(("scraped_at", -1))
    elif sort_by == "upvotes_desc":
        sort_config.append(("upvotes", -1))
        sort_config.append(("scraped_at", -1))
    else:
        sort_config.append(("scraped_at", -1))
        
    issues_cursor = issues_collection.find(query).sort(sort_config).limit(100)
    issues_list = []
    
    for issue in issues_cursor:
        issue['_id'] = str(issue['_id'])
        if "upvotes" not in issue:
            issue["upvotes"] = 0
        issues_list.append(issue)
        
    return {"issues": issues_list}

@app.post("/api/issues/{issue_id}/upvote")
def upvote_issue(issue_id: str):
    try:
        result = issues_collection.update_one(
            {"_id": ObjectId(issue_id)},
            {"$inc": {"upvotes": 1}}
        )
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Issue not found")
        return {"status": "success", "message": "Upvoted"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
