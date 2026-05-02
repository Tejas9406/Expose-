import feedparser
from bs4 import BeautifulSoup
import urllib.parse
from datetime import datetime, timezone
from ai_engine import analyze_issue_with_ai
import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)
db = client.expose_db
issues_collection = db.issues

def generate_google_news_rss_url(query: str):
    """Generates a Google News RSS URL for a given search query."""
    encoded_query = urllib.parse.quote(query)
    return f"https://news.google.com/rss/search?q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en"

def fetch_news_for_region(region: str, keywords: list):
    """
    Fetches news articles from Google News RSS for a specific region and set of keywords.
    """
    articles = []
    for keyword in keywords:
        query = f"{region} {keyword}"
        rss_url = generate_google_news_rss_url(query)
        feed = feedparser.parse(rss_url)
        
        for entry in feed.entries:
            # Clean up the summary with BeautifulSoup
            soup = BeautifulSoup(entry.summary, 'html.parser')
            clean_summary = soup.get_text()
            
            # Run AI Analysis
            print(f"Analyzing: {entry.title}...")
            ai_analysis = analyze_issue_with_ai(clean_summary)
            
            if ai_analysis is None:
                continue

            article_data = {
                "title": entry.title,
                "link": entry.link,
                "summary": clean_summary,
                "published_at": entry.published,
                "region": region,
                "source": "Google News RSS",
                "scraped_at": datetime.now(timezone.utc).isoformat(),
                "upvotes": 0,
                "analysis": ai_analysis
            }
            
            # Prevent duplicate insertion using link
            if not issues_collection.find_one({"link": entry.link}):
                issues_collection.insert_one(article_data)
                print(f"-> Inserted into DB: {ai_analysis['core_topic']} (Rate: {ai_analysis['problem_rate']}%)")
            else:
                print("-> Skipped: Already in DB")
            
            articles.append(article_data)
            
    return articles

import time

DISTRICTS = [
    "Ahmednagar", "Akola", "Amravati", "Aurangabad", "Beed", "Bhandara", "Buldhana",
    "Chandrapur", "Dhule", "Gadchiroli", "Gondia", "Hingoli", "Jalgaon", "Jalna",
    "Kolhapur", "Latur", "Mumbai City", "Mumbai Suburban", "Nagpur", "Nanded",
    "Nandurbar", "Nashik", "Osmanabad", "Palghar", "Parbhani", "Pune", "Raigad",
    "Ratnagiri", "Sangli", "Satara", "Sindhudurg", "Solapur", "Thane", "Wardha",
    "Washim", "Yavatmal"
]

def run_scraper_continuously():
    while True:
        print(f"Starting hourly fetch at {datetime.now(timezone.utc).isoformat()}")
        for region in DISTRICTS:
            try:
                print(f"Fetching news for {region}...")
                fetch_news_for_region(region, ["problem", "complaint", "crisis", "accident", "shortage"])
            except Exception as e:
                print(f"Error fetching for {region}: {e}")
                
        print("Completed hourly fetch. Sleeping for 1 hour...")
        time.sleep(3600)

if __name__ == "__main__":
    run_scraper_continuously()
