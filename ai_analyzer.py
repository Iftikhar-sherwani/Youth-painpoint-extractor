"""
AI Analyzer -- Uses Google Gemini to deeply analyze Reddit posts,
extract pain points, categorize them, and produce a ranked Top 10 report.
"""
import encoding_fix  # Must be first — fixes Windows UTF-8
import json
import os
import csv
import time
from datetime import datetime

from openai import OpenAI
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from config import (
    AI_API_KEY, AI_BASE_URL, AI_MODEL, FOCUS_CATEGORIES, SCORING_WEIGHTS,
    DATA_DIR, PROCESSED_DATA_FILE, ANALYSIS_RESULTS_FILE, CSV_RESULTS_FILE,
)

console = Console(force_terminal=True)


# ──────────────────────────────────────────
# Gemini Setup
# ──────────────────────────────────────────

def setup_ai_client():
    """Initialize and return an OpenAI compatible client."""
    if not AI_API_KEY:
         raise ValueError("Missing API Key in .env file (add GROQ_API_KEY=...)")
    client = OpenAI(api_key=AI_API_KEY, base_url=AI_BASE_URL)
    console.print(f"[green]  [+] AI API connected (Model: {AI_MODEL})[/green]")
    return client


# ──────────────────────────────────────────
# Step 1: Extract pain points from posts
# ──────────────────────────────────────────

def extract_pain_points(client, posts):
    """Analyze posts in batches and extract individual pain points."""
    batch_size = 25
    all_pain_points = []

    total_batches = (len(posts) + batch_size - 1) // batch_size
    console.print(f"  Processing {len(posts)} posts in {total_batches} batches...\n")

    for i in range(0, len(posts), batch_size):
        batch = posts[i : i + batch_size]
        batch_num = i // batch_size + 1

        # Build context string
        posts_context = ""
        for idx, post in enumerate(batch, 1):
            comments_text = " | ".join(post.get("top_comments", [])[:3])
            posts_context += f"""--- Post {idx} ---
Title: {post['title']}
Content: {post['selftext'][:600]}
Subreddit: r/{post['subreddit']}
Regions: {', '.join(post['regions'])}
Category: {post['category']}
Reddit Score: {post['score']}
Top Comments: {comments_text[:400]}

"""

        prompt = f"""You are an expert market researcher analyzing Reddit discussions from South Asia.
Your goal is to find SOFTWARE/APP business opportunities targeting youth (aged 15-25) in
India, Pakistan, Bangladesh, Sri Lanka, Nepal, and nearby countries.

FOCUS ONLY ON: Education and Career related problems.

Analyze these Reddit posts carefully:

{posts_context}

TASK: Extract every unique pain point discussed. For each, return:

[
  {{
    "problem_title": "Short descriptive title (max 10 words)",
    "description": "Clear 2-3 sentence description of the problem",
    "category": "Education" or "Career" or "Education & Career",
    "affected_countries": ["specific countries mentioned or implied"],
    "frequency_score": <1-10, how commonly this appears>,
    "severity_score": <1-10, emotional intensity & urgency>,
    "solvability_score": <1-10, how well an app/software can solve this>,
    "willingness_to_pay": <1-10, signals users would pay>,
    "example_quotes": ["1-2 short quotes from the posts"],
    "potential_solution": "What kind of app/software could solve this",
    "market_opportunity": "Low" or "Medium" or "High",
    "target_users": "Who would use this solution"
  }}
]

RULES:
1. Only include problems genuinely solvable by software/apps
2. Merge obviously identical problems
3. Be specific — no vague problems like "life is hard"
4. Return ONLY a valid JSON array, nothing else
5. Return 5–15 pain points from this batch"""

        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = client.chat.completions.create(
                    model=AI_MODEL,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2
                )
                text = response.choices[0].message.content.strip()

                # Strip markdown code fences if present
                if text.startswith("```"):
                    text = text.split("\n", 1)[1]
                    text = text.rsplit("```", 1)[0]

                batch_results = json.loads(text)
                all_pain_points.extend(batch_results)
                console.print(
                    f"    Batch {batch_num}/{total_batches}: "
                    f"[green]{len(batch_results)} pain points extracted[/green]"
                )
                break
            except json.JSONDecodeError:
                console.print(
                    f"    Batch {batch_num}/{total_batches}: "
                    f"[yellow][!] JSON parse error -- skipping[/yellow]"
                )
                break
            except Exception as e:
                if "429" in str(e) and attempt < max_retries - 1:
                    console.print(f"    Batch {batch_num}/{total_batches}: [yellow]Rate limit 429 hit. Waiting 30s to retry ({attempt+1}/{max_retries})...[/yellow]")
                    time.sleep(30)
                else:
                    console.print(
                        f"    Batch {batch_num}/{total_batches}: "
                        f"[red][X] Error: {e}[/red]"
                    )
                    break

        # Respect Gemini rate limits (free tier = 15 RPM)
        time.sleep(5)

    return all_pain_points


# ──────────────────────────────────────────
# Step 2: Merge duplicates & rank Top 10
# ──────────────────────────────────────────

def merge_and_rank(client, pain_points):
    """Ask Gemini to merge similar pain points and produce the final Top 10."""

    prompt = f"""You are a market research expert. I have {len(pain_points)} raw pain points
extracted from Reddit about Education & Career problems faced by South Asian youth (15-25).

Here are ALL the pain points:

{json.dumps(pain_points, indent=2)}

YOUR TASK:
1. Merge similar/duplicate pain points into single entries
2. Recalculate scores based on merged frequency
3. Compute a FINAL SCORE using:
   final_score = (frequency × 0.40) + (severity × 0.25) + (solvability × 0.20) + (willingness_to_pay × 0.15)
4. Rank by final_score descending
5. Return EXACTLY 10 items

Return a JSON array of exactly 10 objects:
[
  {{
    "rank": 1,
    "problem_title": "Short descriptive title",
    "description": "Clear 2-3 sentence description",
    "category": "Education" or "Career" or "Education & Career",
    "affected_countries": ["countries"],
    "frequency_score": 1-10,
    "severity_score": 1-10,
    "solvability_score": 1-10,
    "willingness_to_pay": 1-10,
    "final_score": <calculated 0-10>,
    "example_quotes": ["2-3 real quotes from the data"],
    "potential_solution": "What app/software could solve this",
    "market_opportunity": "Low" or "Medium" or "High",
    "target_users": "Specific audience",
    "monetization_model": "How the app could make money"
  }}
]

Return ONLY valid JSON, no other text."""

    try:
        response = client.chat.completions.create(
            model=AI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1
        )
        text = response.choices[0].message.content.strip()

        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            text = text.rsplit("```", 1)[0]

        top_10 = json.loads(text)
        return top_10[:10]

    except Exception as e:
        console.print(f"  [yellow][!] Gemini merge failed ({e}), using manual ranking...[/yellow]")

        # Fallback: manual scoring
        for item in pain_points:
            item["final_score"] = round(
                item.get("frequency_score", 5) * SCORING_WEIGHTS["frequency"]
                + item.get("severity_score", 5) * SCORING_WEIGHTS["severity"]
                + item.get("solvability_score", 5) * SCORING_WEIGHTS["solvability"]
                + item.get("willingness_to_pay", 5) * SCORING_WEIGHTS["willingness_to_pay"],
                2,
            )
        pain_points.sort(key=lambda x: x["final_score"], reverse=True)

        # Add ranks
        for idx, item in enumerate(pain_points[:10], 1):
            item["rank"] = idx
            item.setdefault("monetization_model", "Freemium / Subscription")

        return pain_points[:10]


# ──────────────────────────────────────────
# Step 3: Save results
# ──────────────────────────────────────────

def save_to_csv(results):
    """Save the Top 10 results to timestamped + latest CSV files."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    timestamped_csv = os.path.join(DATA_DIR, f"results_{timestamp}.csv")

    fieldnames = [
        "rank", "problem_title", "description", "category",
        "affected_countries", "frequency_score", "severity_score",
        "solvability_score", "willingness_to_pay", "final_score",
        "potential_solution", "market_opportunity", "target_users",
        "monetization_model", "example_quotes",
    ]

    for filepath in [timestamped_csv, CSV_RESULTS_FILE]:
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for result in results:
                row = {}
                for key in fieldnames:
                    val = result.get(key, "")
                    if isinstance(val, list):
                        val = " | ".join(str(v) for v in val)
                    row[key] = val
                writer.writerow(row)

    console.print(f"  [green]>> Timestamped CSV : {timestamped_csv}[/green]")
    console.print(f"  [green]>> Latest CSV      : {CSV_RESULTS_FILE}[/green]")
    return timestamped_csv


def save_to_json(results, total_posts, total_pain_points):
    """Save full analysis results to JSON."""
    data = {
        "analyzed_at": datetime.now().isoformat(),
        "total_posts_analyzed": total_posts,
        "total_pain_points_extracted": total_pain_points,
        "focus_categories": FOCUS_CATEGORIES,
        "scoring_weights": SCORING_WEIGHTS,
        "top_10": results,
    }
    with open(ANALYSIS_RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    console.print(f"  [green]>> JSON results    : {ANALYSIS_RESULTS_FILE}[/green]")


# ──────────────────────────────────────────
# Display: Terminal Table
# ──────────────────────────────────────────

def display_results_table(results):
    """Print a beautiful Top-10 table in the terminal."""
    table = Table(
        title="\n TOP 10 YOUTH PAIN POINTS -- Education & Career",
        title_style="bold cyan",
        show_lines=True,
        padding=(0, 1),
        expand=True,
    )

    table.add_column("#", style="bold yellow", justify="center", width=3)
    table.add_column("Problem", style="bold white", width=24)
    table.add_column("Category", style="cyan", width=14)
    table.add_column("Countries", style="green", width=20)
    table.add_column("Score", style="bold magenta", justify="center", width=6)
    table.add_column("Opportunity", justify="center", width=8)
    table.add_column("Potential Solution", style="dim", width=30)

    opp_colors = {"High": "bold green", "Medium": "yellow", "Low": "red"}

    for r in results:
        countries = r.get("affected_countries", [])
        if isinstance(countries, list):
            countries = ", ".join(countries)

        opp = r.get("market_opportunity", "Medium")
        opp_styled = f"[{opp_colors.get(opp, '')}]{opp}[/{opp_colors.get(opp, '')}]"

        table.add_row(
            str(r.get("rank", "")),
            r.get("problem_title", ""),
            r.get("category", ""),
            str(countries)[:20],
            f"{r.get('final_score', 0):.1f}",
            opp_styled,
            str(r.get("potential_solution", ""))[:30],
        )

    console.print(table)


# ──────────────────────────────────────────
# Main Entry Point
# ──────────────────────────────────────────

def run_analysis():
    """
    Full analysis pipeline:
    1. Load processed posts
    2. Extract pain points via Gemini
    3. Merge duplicates & rank
    4. Save CSV + JSON
    5. Display terminal table
    """
    console.print("\n[bold cyan]====================================================[/bold cyan]")
    console.print("[bold cyan]  AI ANALYZER -- Gemini-Powered Pain Point Analysis[/bold cyan]")
    console.print("[bold cyan]====================================================[/bold cyan]\n")

    # Load processed data
    if not os.path.exists(PROCESSED_DATA_FILE):
        console.print("[red]  [X] No processed data found. Run the data processor first.[/red]")
        return None

    with open(PROCESSED_DATA_FILE, "r", encoding="utf-8") as f:
        processed = json.load(f)

    posts = processed.get("posts", [])
    console.print(f"  Loaded [yellow]{len(posts)}[/yellow] relevant posts for analysis\n")

    if not posts:
        console.print("[red]  [X] No posts to analyze.[/red]")
        return None

    # Setup AI Client
    client = setup_ai_client()

    # Step 1: Extract pain points
    console.print("\n  [bold]Step 1/3 · Extracting pain points from posts...[/bold]")
    pain_points = extract_pain_points(client, posts)
    console.print(f"\n  [green]-> {len(pain_points)} total pain points extracted[/green]\n")

    if not pain_points:
        console.print("[red]  [X] No pain points extracted. Try again or check data quality.[/red]")
        return None

    # Step 2: Merge & rank
    console.print("  [bold]Step 2/3 · Merging duplicates & ranking Top 10...[/bold]")
    top_10 = merge_and_rank(client, pain_points)
    console.print(f"  [green]-> Final Top 10 ranked![/green]\n")

    # Step 3: Save
    console.print("  [bold]Step 3/3 · Saving results...[/bold]")
    os.makedirs(DATA_DIR, exist_ok=True)
    save_to_json(top_10, len(posts), len(pain_points))
    csv_path = save_to_csv(top_10)

    # Display
    display_results_table(top_10)

    console.print(
        Panel(
            f"[bold green][OK] Analysis complete![/bold green]\n\n"
            f"  Posts analyzed     : {len(posts)}\n"
            f"  Pain points found  : {len(pain_points)}\n"
            f"  CSV report         : {csv_path}\n"
            f"  Next scheduled run : in 3 days",
            title="Summary",
            border_style="cyan",
        )
    )

    return {
        "top_10": top_10,
        "total_posts": len(posts),
        "total_pain_points": len(pain_points),
        "csv_path": csv_path,
    }


if __name__ == "__main__":
    run_analysis()
