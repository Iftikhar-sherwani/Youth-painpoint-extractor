"""
Configuration for Youth Pain Points Extractor.
All settings, subreddit lists, keywords, and scoring weights.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ──────────────────────────────────────────
# API Credentials
# ──────────────────────────────────────────
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET")
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "YouthPainPointsExtractor/1.0")
REDDIT_USERNAME = os.getenv("REDDIT_USERNAME")
REDDIT_PASSWORD = os.getenv("REDDIT_PASSWORD")

# ──────────────────────────────────────────
# AI API Settings (Works for Groq, OpenRouter, OpenAI, etc.)
# ──────────────────────────────────────────
AI_API_KEY = os.getenv("GROQ_API_KEY", os.getenv("GEMINI_API_KEY")) 
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.groq.com/openai/v1") 
AI_MODEL = os.getenv("AI_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct")

# ──────────────────────────────────────────
# Target Subreddits (Education & Career focused)
# ──────────────────────────────────────────
TARGET_SUBREDDITS = [
    # India
    "india", "IndiaSpeaks", "AskIndia", "Indian_Academia",
    "developersIndia", "IndianTeenagers", "Btechtards",
    "JEENEETards", "indian_colleges",
    # Pakistan
    "pakistan",
    # Bangladesh
    "bangladesh",
    # Sri Lanka
    "srilanka",
    # Nepal
    "nepal",
    # Regional / Diaspora
    "SouthAsia", "ABCDesis", "desi",
    # Career & Education
    "careerguidance", "cscareerquestions", "college",
    "gradadmissions", "ApplyingToCollege",
    # Startup / Entrepreneurship
    "startups", "Entrepreneur", "SideProject",
]

# ──────────────────────────────────────────
# Search Keywords (Education & Career pain points)
# ──────────────────────────────────────────
SEARCH_KEYWORDS = [
    # Education pain points
    "education system broken",
    "college scam",
    "online learning frustration",
    "can't find good courses",
    "skill gap education",
    "exam stress",
    "tuition expensive",
    "education quality poor",
    "wish there was an app for studying",
    "need a tool for learning",
    "struggling with studies",
    # Career pain points
    "can't find job",
    "job market frustrating",
    "unemployment youth",
    "no internship opportunities",
    "career guidance needed",
    "resume rejected",
    "interview preparation",
    "freelancing problems",
    "salary too low",
    "struggling to get hired",
    # Software-solvable
    "need an app for",
    "would pay for a tool",
    "startup idea career",
    "startup idea education",
    "someone should build",
    "why is there no app",
    "automate career",
]

# ──────────────────────────────────────────
# Target Countries
# ──────────────────────────────────────────
TARGET_COUNTRIES = [
    "India", "Pakistan", "Bangladesh",
    "Sri Lanka", "Nepal", "Myanmar",
    "Bhutan", "Maldives",
]

# ──────────────────────────────────────────
# Focus Categories
# ──────────────────────────────────────────
FOCUS_CATEGORIES = ["Education", "Career"]

# ──────────────────────────────────────────
# Scoring Weights (must sum to 1.0)
# ──────────────────────────────────────────
SCORING_WEIGHTS = {
    "frequency": 0.40,
    "severity": 0.25,
    "solvability": 0.20,
    "willingness_to_pay": 0.15,
}

# ──────────────────────────────────────────
# Data Paths
# ──────────────────────────────────────────
DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
RAW_POSTS_FILE = os.path.join(DATA_DIR, "raw_posts.json")
PROCESSED_DATA_FILE = os.path.join(DATA_DIR, "processed_data.json")
ANALYSIS_RESULTS_FILE = os.path.join(DATA_DIR, "analysis_results.json")
CSV_RESULTS_FILE = os.path.join(DATA_DIR, "results.csv")

# ──────────────────────────────────────────
# Reddit Scraper Settings
# ──────────────────────────────────────────
MAX_POSTS_PER_SEARCH = 10       # Posts per keyword per subreddit
MAX_COMMENTS_PER_POST = 5       # Top comments to fetch per post
RATE_LIMIT_SLEEP = 2            # Seconds between subreddit switches
SEARCH_TIME_FILTER = "week"     # API only accepts hour/day/week/month/year. We use 'week' but code explicitly skips everything older than 4 days.

# ──────────────────────────────────────────
# Scheduler Settings
# ──────────────────────────────────────────
SCAN_INTERVAL_DAYS = 3          # Run every N days
