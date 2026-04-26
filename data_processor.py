"""
Data Processor -- Cleans, filters, and scores raw Reddit data.
Applies region detection, youth relevance scoring, software solvability analysis,
and Education/Career filtering.
"""
import encoding_fix  # Must be first — fixes Windows UTF-8
import json
import os
from datetime import datetime
from rich.console import Console
from config import (
    DATA_DIR, RAW_POSTS_FILE, PROCESSED_DATA_FILE,
    FOCUS_CATEGORIES,
)

console = Console(force_terminal=True)

# ──────────────────────────────────────────
# Detection Keyword Dictionaries
# ──────────────────────────────────────────

REGION_KEYWORDS = {
    "India": [
        "india", "indian", "delhi", "mumbai", "bangalore", "bengaluru",
        "chennai", "hyderabad", "pune", "kolkata", "jaipur", "lucknow",
        "ahmedabad", "jee", "neet", "iit", "nit", "cbse", "icse",
        "upsc", "btech", "b.tech", "lakh", "crore", "rupee", "inr", "₹",
    ],
    "Pakistan": [
        "pakistan", "pakistani", "karachi", "lahore", "islamabad",
        "rawalpindi", "peshawar", "faisalabad", "pkr",
    ],
    "Bangladesh": [
        "bangladesh", "bangladeshi", "dhaka", "chittagong",
        "sylhet", "rajshahi", "bdt", "taka",
    ],
    "Sri Lanka": [
        "sri lanka", "srilanka", "sri lankan", "colombo",
        "kandy", "sinhalese",
    ],
    "Nepal": [
        "nepal", "nepali", "kathmandu", "pokhara", "npr",
    ],
}

YOUTH_INDICATORS = [
    "student", "college", "university", "school", "teenager", "teen",
    "graduate", "graduation", "undergraduate", "fresher", "freshman",
    "internship", "intern", "first job", "entry level", "entry-level",
    "campus", "hostel", "dorm", "semester", "exam", "assignment",
    "placement", "campus placement", "year old", "years old",
    "parents won't", "parents don't", "my parents", "pocket money",
    "gen z", "young professional", "fresh graduate",
]

SOFTWARE_INDICATORS = [
    "app", "application", "software", "tool", "platform", "website",
    "automate", "automation", "digital", "online", "mobile",
    "bot", "ai", "algorithm", "dashboard", "api", "saas",
    "subscription", "startup", "tech solution", "build",
    "chrome extension", "browser extension", "plugin",
]

PAYMENT_INDICATORS = [
    "would pay", "willing to pay", "shut up and take my money",
    "subscription", "premium", "paid", "worth paying",
    "invest in", "spend money on", "buy", "purchase",
    "freemium", "monthly fee", "affordable", "pricing",
    "take my money", "how much would",
]

EDUCATION_KEYWORDS = [
    "education", "study", "studying", "learn", "learning", "course",
    "college", "university", "school", "exam", "exams", "teacher",
    "professor", "curriculum", "degree", "tuition", "scholarship",
    "academic", "skill", "training", "certification", "online course",
    "coaching", "tutoring", "lecture", "assignment", "homework",
    "textbook", "syllabus", "mooc", "edtech", "e-learning",
    "competitive exam", "entrance exam", "board exam",
]

CAREER_KEYWORDS = [
    "career", "job", "jobs", "employment", "hire", "hiring", "resume",
    "cv", "interview", "salary", "internship", "freelance", "freelancing",
    "remote work", "workplace", "promotion", "skill gap", "unemploy",
    "unemployment", "profession", "linkedin", "portfolio", "networking",
    "mentor", "mentoring", "guidance", "work experience", "placement",
    "recruit", "recruitment", "layoff", "fired", "job search",
    "job market", "career switch", "career change", "upskill",
]


# ──────────────────────────────────────────
# Scoring Functions
# ──────────────────────────────────────────

def detect_regions(text):
    """Detect which South Asian countries a post relates to."""
    text_lower = text.lower()
    detected = []
    for country, keywords in REGION_KEYWORDS.items():
        if any(kw in text_lower for kw in keywords):
            detected.append(country)
    return detected if detected else ["South Asia (General)"]


def score_youth_relevance(text):
    """Score how relevant a post is to youth aged 15-25 (0.0 – 1.0)."""
    text_lower = text.lower()
    matches = sum(1 for ind in YOUTH_INDICATORS if ind in text_lower)
    return round(min(matches / 5, 1.0), 2)


def score_software_solvability(text):
    """Score how well software can solve the discussed problem (0.0 – 1.0)."""
    text_lower = text.lower()
    matches = sum(1 for ind in SOFTWARE_INDICATORS if ind in text_lower)
    return round(min(matches / 3, 1.0), 2)


def score_payment_willingness(text):
    """Score explicit or implicit willingness to pay (0.0 – 1.0)."""
    text_lower = text.lower()
    matches = sum(1 for ind in PAYMENT_INDICATORS if ind in text_lower)
    return round(min(matches / 2, 1.0), 2)


def classify_category(text):
    """Classify a post as Education, Career, or both."""
    text_lower = text.lower()
    edu_score = sum(1 for kw in EDUCATION_KEYWORDS if kw in text_lower)
    career_score = sum(1 for kw in CAREER_KEYWORDS if kw in text_lower)

    is_relevant = (edu_score + career_score) >= 2

    if edu_score > 0 and career_score > 0:
        category = "Education & Career"
    elif edu_score > career_score:
        category = "Education"
    else:
        category = "Career"

    return is_relevant, category, edu_score, career_score


# ──────────────────────────────────────────
# Main Processing Pipeline
# ──────────────────────────────────────────

def process_data():
    """
    Load raw posts, filter for relevance, compute scores, and rank.
    Returns the list of processed posts sorted by overall relevance.
    """
    console.print("\n[bold cyan]====================================================[/bold cyan]")
    console.print("[bold cyan]  DATA PROCESSOR -- Filtering & Scoring[/bold cyan]")
    console.print("[bold cyan]====================================================[/bold cyan]\n")

    # Load raw posts
    if not os.path.exists(RAW_POSTS_FILE):
        console.print("[red]  [X] No raw data found. Run the scraper first.[/red]")
        return []

    with open(RAW_POSTS_FILE, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    posts = raw_data.get("posts", [])
    console.print(f"  Loaded [yellow]{len(posts)}[/yellow] raw posts")

    processed = []
    category_counts = {"Education": 0, "Career": 0, "Education & Career": 0}
    country_counts = {}

    for post in posts:
        # Combine all text for analysis
        full_text = f"{post['title']} {post['selftext']} "
        full_text += " ".join(c["body"] for c in post.get("comments", []))

        # ── Filter: Must be Education or Career related ──
        is_relevant, category, edu_score, career_score = classify_category(full_text)
        if not is_relevant:
            continue

        # ── Detect region ──
        regions = detect_regions(full_text)

        # ── Compute scores ──
        youth_score = score_youth_relevance(full_text)
        software_score = score_software_solvability(full_text)
        payment_score = score_payment_willingness(full_text)

        # Normalize reddit score (cap at 500 for scaling)
        reddit_score_normalized = min(post["score"] / 500, 1.0)

        # Overall relevance (weighted composite)
        overall = round(
            youth_score * 0.30
            + software_score * 0.30
            + payment_score * 0.20
            + reddit_score_normalized * 0.20,
            3,
        )

        processed_post = {
            "id": post["id"],
            "title": post["title"],
            "selftext": post["selftext"][:1500],
            "subreddit": post["subreddit"],
            "score": post["score"],
            "url": post["url"],
            "regions": regions,
            "category": category,
            "youth_relevance": youth_score,
            "software_solvability": software_score,
            "payment_willingness": payment_score,
            "overall_relevance": overall,
            "top_comments": [c["body"][:400] for c in post.get("comments", [])[:5]],
            "created_utc": post["created_utc"],
        }
        processed.append(processed_post)

        # Track stats
        category_counts[category] = category_counts.get(category, 0) + 1
        for region in regions:
            country_counts[region] = country_counts.get(region, 0) + 1

    # Sort by overall relevance (highest first)
    processed.sort(key=lambda x: x["overall_relevance"], reverse=True)

    # ── Save ──
    os.makedirs(DATA_DIR, exist_ok=True)
    output = {
        "processed_at": datetime.now().isoformat(),
        "total_raw_posts": len(posts),
        "total_relevant_posts": len(processed),
        "category_distribution": category_counts,
        "country_distribution": country_counts,
        "posts": processed,
    }

    with open(PROCESSED_DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    # ── Summary ──
    console.print(f"\n  [bold green][OK] {len(processed)} relevant posts[/bold green] (from {len(posts)} raw)")
    console.print(f"  [dim]Saved to {PROCESSED_DATA_FILE}[/dim]\n")

    console.print("  [bold]Category Breakdown:[/bold]")
    for cat, count in category_counts.items():
        if count > 0:
            console.print(f"    - {cat}: [cyan]{count}[/cyan]")

    console.print("\n  [bold]Country Breakdown:[/bold]")
    for country, count in sorted(country_counts.items(), key=lambda x: x[1], reverse=True):
        console.print(f"    - {country}: [cyan]{count}[/cyan]")

    return processed


if __name__ == "__main__":
    process_data()
