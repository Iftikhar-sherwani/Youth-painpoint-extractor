"""
Reddit Deep Scraper — Fetches posts & comments from South Asian subreddits.
Uses PRAW (Python Reddit API Wrapper) with multi-pass keyword search.
"""
import encoding_fix  # Must be first — fixes Windows UTF-8
import praw
import json
import time
import os
from datetime import datetime
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from config import (
    REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USER_AGENT,
    TARGET_SUBREDDITS, SEARCH_KEYWORDS,
    MAX_POSTS_PER_SEARCH, MAX_COMMENTS_PER_POST,
    RATE_LIMIT_SLEEP, SEARCH_TIME_FILTER,
    DATA_DIR, RAW_POSTS_FILE,
)

console = Console(force_terminal=True)


def create_reddit_instance():
    """Create and return a Reddit API instance (read-only mode)."""
    try:
        reddit = praw.Reddit(
            client_id=REDDIT_CLIENT_ID,
            client_secret=REDDIT_CLIENT_SECRET,
            user_agent=REDDIT_USER_AGENT,
        )
        # Verify connection with a simple read-only check
        reddit.subreddit("india").id
        console.print("[green][+] Reddit API connected (read-only mode)[/green]")
        return reddit
    except Exception as e:
        console.print(f"[red][X] Reddit API connection failed: {e}[/red]")
        console.print("[yellow]  Check your REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET in .env[/yellow]")
        raise


def fetch_posts_from_subreddit(reddit, subreddit_name, keyword, limit=MAX_POSTS_PER_SEARCH):
    """Fetch posts from a subreddit matching a keyword."""
    posts = []
    try:
        subreddit = reddit.subreddit(subreddit_name)
        search_results = subreddit.search(
            keyword,
            limit=limit,
            sort="relevance",
            time_filter=SEARCH_TIME_FILTER,
        )

        for submission in search_results:
            # Check if post is older than 4 days (4 * 24 * 60 * 60 seconds)
            if (time.time() - submission.created_utc) > 345600:
                continue

            # Fetch top comments
            submission.comment_sort = "best"
            submission.comments.replace_more(limit=0)

            comments = []
            for comment in submission.comments[:MAX_COMMENTS_PER_POST]:
                if hasattr(comment, "body") and comment.body not in ("[deleted]", "[removed]"):
                    comments.append({
                        "body": comment.body,
                        "score": comment.score,
                        "author": str(comment.author) if comment.author else "[deleted]",
                    })

            post = {
                "id": submission.id,
                "title": submission.title,
                "selftext": submission.selftext or "",
                "subreddit": subreddit_name,
                "score": submission.score,
                "upvote_ratio": submission.upvote_ratio,
                "num_comments": submission.num_comments,
                "url": f"https://reddit.com{submission.permalink}",
                "created_utc": submission.created_utc,
                "author": str(submission.author) if submission.author else "[deleted]",
                "author_flair": submission.author_flair_text,
                "link_flair": submission.link_flair_text,
                "comments": comments,
            }
            posts.append(post)

    except Exception as e:
        # Silently handle errors for individual subreddit/keyword combos
        pass

    return posts


def run_scraper():
    """
    Main scraping function.
    Iterates over all target subreddits × search keywords and collects unique posts.
    Returns the list of collected posts.
    """
    console.print("\n[bold cyan]====================================================[/bold cyan]")
    console.print("[bold cyan]  REDDIT DEEP SEARCH - Youth Pain Points Extractor[/bold cyan]")
    console.print("[bold cyan]====================================================[/bold cyan]")
    console.print(f"\n  Subreddits : [yellow]{len(TARGET_SUBREDDITS)}[/yellow]")
    console.print(f"  Keywords   : [yellow]{len(SEARCH_KEYWORDS)}[/yellow]")
    console.print(f"  Time range : [yellow]{SEARCH_TIME_FILTER}[/yellow]\n")

    reddit = create_reddit_instance()

    all_posts = []
    seen_ids = set()
    total_tasks = len(TARGET_SUBREDDITS) * len(SEARCH_KEYWORDS)
    skipped_subreddits = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(bar_width=40),
        TextColumn("[cyan]{task.percentage:>3.0f}%"),
        TextColumn("|"),
        TimeElapsedColumn(),
        console=console,
    ) as progress:
        task = progress.add_task("Starting scan...", total=total_tasks)

        for subreddit_name in TARGET_SUBREDDITS:
            subreddit_post_count = 0

            for keyword in SEARCH_KEYWORDS:
                progress.update(
                    task,
                    description=f"[white]r/{subreddit_name}[/white] -> [dim]{keyword[:35]}[/dim]"
                )

                posts = fetch_posts_from_subreddit(reddit, subreddit_name, keyword)

                for post in posts:
                    if post["id"] not in seen_ids:
                        seen_ids.add(post["id"])
                        all_posts.append(post)
                        subreddit_post_count += 1

                progress.advance(task)
                time.sleep(0.5)  # Small delay between searches

            # Larger delay between subreddits
            time.sleep(RATE_LIMIT_SLEEP)

            if subreddit_post_count == 0:
                skipped_subreddits.append(subreddit_name)

    # ── Save raw posts ──
    os.makedirs(DATA_DIR, exist_ok=True)

    scan_data = {
        "scan_timestamp": datetime.now().isoformat(),
        "total_posts": len(all_posts),
        "subreddits_scanned": len(TARGET_SUBREDDITS),
        "subreddits_with_results": len(TARGET_SUBREDDITS) - len(skipped_subreddits),
        "keywords_used": len(SEARCH_KEYWORDS),
        "posts": all_posts,
    }

    with open(RAW_POSTS_FILE, "w", encoding="utf-8") as f:
        json.dump(scan_data, f, indent=2, ensure_ascii=False)

    # ── Summary ──
    console.print(f"\n[bold green]  [OK] Collected {len(all_posts)} unique posts[/bold green]")
    console.print(f"  [dim]Saved to {RAW_POSTS_FILE}[/dim]")

    if skipped_subreddits:
        console.print(f"  [yellow][!] {len(skipped_subreddits)} subreddits returned no results[/yellow]")

    return all_posts


if __name__ == "__main__":
    run_scraper()
