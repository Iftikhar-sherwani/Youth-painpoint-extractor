"""
Flask Web Dashboard — Serves the interactive results dashboard.
Provides API endpoints for viewing results and triggering new scans.
"""
import json
import os
import threading
from datetime import datetime

from flask import Flask, render_template, jsonify, send_file
from config import DATA_DIR, ANALYSIS_RESULTS_FILE, CSV_RESULTS_FILE

app = Flask(__name__)

# Track scan status
scan_status = {"running": False, "last_run": None, "message": ""}


@app.route("/")
def index():
    """Serve the main dashboard page."""
    return render_template("index.html")


@app.route("/api/results")
def get_results():
    """Return the latest analysis results as JSON."""
    if not os.path.exists(ANALYSIS_RESULTS_FILE):
        return jsonify({
            "status": "no_data",
            "message": "No analysis results found. Run the pipeline first.",
            "top_10": [],
        })

    with open(ANALYSIS_RESULTS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    return jsonify({
        "status": "ok",
        "analyzed_at": data.get("analyzed_at", ""),
        "total_posts_analyzed": data.get("total_posts_analyzed", 0),
        "total_pain_points_extracted": data.get("total_pain_points_extracted", 0),
        "focus_categories": data.get("focus_categories", []),
        "top_10": data.get("top_10", []),
    })


@app.route("/api/scan", methods=["POST"])
def trigger_scan():
    """Trigger a new pipeline run in the background."""
    if scan_status["running"]:
        return jsonify({"status": "already_running", "message": "A scan is already in progress."}), 409

    def background_scan():
        scan_status["running"] = True
        scan_status["message"] = "Pipeline is running..."
        try:
            from run_pipeline import run_full_pipeline
            success = run_full_pipeline()
            scan_status["message"] = "Completed successfully!" if success else "Completed with issues."
        except Exception as e:
            scan_status["message"] = f"Failed: {str(e)}"
        finally:
            scan_status["running"] = False
            scan_status["last_run"] = datetime.now().isoformat()

    thread = threading.Thread(target=background_scan, daemon=True)
    thread.start()

    return jsonify({"status": "started", "message": "Pipeline scan started in background."})


@app.route("/api/scan/status")
def get_scan_status():
    """Return current scan status."""
    return jsonify(scan_status)


@app.route("/api/download/csv")
def download_csv():
    """Download the latest CSV report."""
    if not os.path.exists(CSV_RESULTS_FILE):
        return jsonify({"error": "No CSV report available."}), 404
    return send_file(
        os.path.abspath(CSV_RESULTS_FILE),
        as_attachment=True,
        download_name=f"youth_painpoints_{datetime.now().strftime('%Y%m%d')}.csv",
    )


@app.route("/api/history")
def get_history():
    """List all past CSV result files."""
    if not os.path.exists(DATA_DIR):
        return jsonify({"files": []})

    csv_files = sorted(
        [f for f in os.listdir(DATA_DIR) if f.startswith("results_") and f.endswith(".csv")],
        reverse=True,
    )
    history = []
    for fname in csv_files:
        filepath = os.path.join(DATA_DIR, fname)
        stat = os.stat(filepath)
        history.append({
            "filename": fname,
            "size_kb": round(stat.st_size / 1024, 1),
            "created": datetime.fromtimestamp(stat.st_mtime).isoformat(),
        })

    return jsonify({"files": history})


if __name__ == "__main__":
    os.makedirs(DATA_DIR, exist_ok=True)
    app.run(debug=True, host="127.0.0.1", port=5000)
