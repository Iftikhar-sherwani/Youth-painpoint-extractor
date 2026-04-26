"""
Pipeline Orchestrator — Runs the full extraction pipeline end-to-end:
  1. Reddit Deep Search (scraper)
  2. Data Processing & Filtering
  3. AI-Powered Analysis (Gemini)

Can be run manually or triggered by the scheduler.
"""
import encoding_fix  # Must be first — fixes Windows UTF-8
import sys
import time
from datetime import datetime
from rich.console import Console
from rich.panel import Panel

from reddit_scraper import run_scraper
from data_processor import process_data
from ai_analyzer import run_analysis

console = Console(force_terminal=True)


def run_full_pipeline():
    """Execute the complete pain-point extraction pipeline."""
    start_time = time.time()

    console.print(Panel(
        "[bold white]Youth Pain Points Extractor[/bold white]\n"
        "[dim]Deep-searching Reddit for Education & Career problems\n"
        "faced by South Asian youth (15-25)[/dim]\n\n"
        f"[cyan]Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/cyan]",
        title=">> Pipeline Starting",
        border_style="bold cyan",
        padding=(1, 4),
    ))

    # -- Phase 1: Scrape Reddit --
    console.print("\n[bold white on blue]  PHASE 1 / 3  [/bold white on blue] Reddit Deep Search\n")
    try:
        posts = run_scraper()
        if not posts:
            console.print("[red]No posts collected. Aborting pipeline.[/red]")
            return False
    except Exception as e:
        console.print(f"[red]Scraper failed: {e}[/red]")
        return False

    # -- Phase 2: Process Data --
    console.print("\n[bold white on blue]  PHASE 2 / 3  [/bold white on blue] Data Processing\n")
    try:
        processed = process_data()
        if not processed:
            console.print("[red]No relevant posts after filtering. Aborting pipeline.[/red]")
            return False
    except Exception as e:
        console.print(f"[red]Processor failed: {e}[/red]")
        return False

    # -- Phase 3: AI Analysis --
    console.print("\n[bold white on blue]  PHASE 3 / 3  [/bold white on blue] AI Analysis\n")
    try:
        results = run_analysis()
        if not results:
            console.print("[red]Analysis produced no results.[/red]")
            return False
    except Exception as e:
        console.print(f"[red]Analyzer failed: {e}[/red]")
        return False

    # -- Done --
    elapsed = time.time() - start_time
    minutes = int(elapsed // 60)
    seconds = int(elapsed % 60)

    console.print(Panel(
        f"[bold green]Pipeline completed successfully![/bold green]\n\n"
        f"  Total time  : {minutes}m {seconds}s\n"
        f"  Posts found  : {results['total_posts']}\n"
        f"  Pain points  : {results['total_pain_points']}\n"
        f"  CSV saved    : {results['csv_path']}",
        title="[OK] Pipeline Complete",
        border_style="bold green",
        padding=(1, 4),
    ))

    return True


if __name__ == "__main__":
    success = run_full_pipeline()
    sys.exit(0 if success else 1)
