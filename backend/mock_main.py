from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from datetime import datetime, timezone

app = FastAPI(title="Expose++ API (Mock)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

mock_issues = [
    {
        "_id": "1",
        "title": "Severe Water Shortage in Karvir Taluka",
        "link": "https://example.com/news1",
        "region": "Kolhapur",
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "upvotes": 12,
        "analysis": {
            "core_topic": "Water Scarcity",
            "problem_rate": 85,
            "ai_reasoning": "Multiple reports of pipeline bursts and dry taps for 5 days.",
            "confidence_score": 95,
            "government_body": "Municipal Water Department",
            "specific_location": "Karvir",
            "ai_suggested_solution": "Immediate repair of the main pipeline and temporary water tanker supply."
        }
    },
    {
        "_id": "2",
        "title": "Large Potholes causing Accidents on High Street",
        "link": "https://example.com/news2",
        "region": "Sangli",
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "upvotes": 45,
        "analysis": {
            "core_topic": "Infrastructure",
            "problem_rate": 70,
            "ai_reasoning": "Accident reports and heavy traffic congestion due to poor road conditions.",
            "confidence_score": 90,
            "government_body": "PWD",
            "specific_location": "High Street",
            "ai_suggested_solution": "Resurfacing of the stretch and implementation of traffic safety measures."
        }
    },
    {
        "_id": "3",
        "title": "Noise Pollution from Late Night Construction",
        "link": "https://example.com/news3",
        "region": "Kolhapur",
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "upvotes": 5,
        "analysis": {
            "core_topic": "Pollution",
            "problem_rate": 40,
            "ai_reasoning": "Local resident complaints about noise levels exceeding legal limits at night.",
            "confidence_score": 80,
            "government_body": "Police / Environmental Board",
            "specific_location": "City Center",
            "ai_suggested_solution": "Strict enforcement of construction working hours."
        }
    }
]

@app.get("/")
def read_root():
    return {"status": "Expose++ API is running (MOCK MODE)."}

@app.get("/api/test-db")
def test_db():
    return {"status": "Mock DB connection successful"}

@app.get("/api/issues")
def get_issues(
    region: Optional[str] = None,
    time_range: Optional[str] = "all",
    sort_by: Optional[str] = "severity_desc",
    topic: Optional[str] = None
):
    # Simple mock filtering
    filtered = mock_issues
    if region and region.lower() != "global":
        filtered = [i for i in filtered if i['region'].lower() == region.lower()]
    
    if topic:
        filtered = [i for i in filtered if i['analysis']['core_topic'].lower() == topic.lower()]
        
    return {"issues": filtered}

@app.post("/api/issues/{issue_id}/upvote")
def upvote_issue(issue_id: str):
    for issue in mock_issues:
        if issue["_id"] == issue_id:
            issue["upvotes"] += 1
            return {"status": "success", "message": "Upvoted"}
    raise HTTPException(status_code=404, detail="Issue not found")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
