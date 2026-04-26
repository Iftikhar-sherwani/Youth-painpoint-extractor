"""
Scheduler -- Runs the full pipeline automatically every 3 days.
Can be run as a background process or registered as a Windows service.
"""
import encoding_fix  # Must be first — fixes Windows UTF-8
import sys
import schedule
import time
from datetime import datetime
from rich.console import Console
from rich.panel import Panel

from run_pipeline import run_full_pipeline
from config import SCAN_INTERVAL_DAYS

console = Console(force_terminal=True)


def scheduled_job():
    """Wrapper for the scheduled pipeline run."""
    console.print(f"\n[bold cyan]>> Scheduled run triggered at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/bold cyan]\n")
    try:
        success = run_full_pipeline()
        if success:
            console.print("[bold green][OK] Scheduled run completed successfully![/bold green]")
        else:
            console.print("[bold red][!] Scheduled run completed with issues.[/bold red]")
    except Exception as e:
        console.print(f"[bold red][X] Scheduled run failed: {e}[/bold red]")


def main():
    """Start the scheduler daemon."""
    console.print(Panel(
        f"[bold white]Youth Pain Points Extractor -- Scheduler[/bold white]\n\n"
        f"  Run interval : Every [cyan]{SCAN_INTERVAL_DAYS} days[/cyan]\n"
        f"  Started at   : [cyan]{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/cyan]\n\n"
        f"[dim]The pipeline will run immediately once, then repeat every {SCAN_INTERVAL_DAYS} days.\n"
        f"Press Ctrl+C to stop the scheduler.[/dim]",
        title="Scheduler Active",
        border_style="bold cyan",
        padding=(1, 4),
    ))

    # Run once immediately on start
    scheduled_job()

    # Schedule subsequent runs
    schedule.every(SCAN_INTERVAL_DAYS).days.do(scheduled_job)

    console.print(f"\n[dim]Next run scheduled in {SCAN_INTERVAL_DAYS} days. Waiting...[/dim]")

    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        console.print("\n[yellow]Scheduler stopped by user.[/yellow]")
        sys.exit(0)


if __name__ == "__main__":
    main()
