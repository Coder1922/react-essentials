"""
=============================================================================
Module: app.py
Owner: Team Member 3 & 4 (Lightweight Flask REST API & Static UI Server)
Purpose:
    Serves the static navy-dark web interface from `web/` and exposes clean
    REST API endpoints backed by the modular Python RecruitmentSystem.
=============================================================================
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from flask import Flask, jsonify, request, send_file, send_from_directory

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.system import RecruitmentSystem

WEB_DIR = PROJECT_ROOT / "web"
RESUMES_DIR = PROJECT_ROOT / "data" / "resumes"
REPORTS_DIR = PROJECT_ROOT / "reports"


def create_app(sys_mgr: Optional[RecruitmentSystem] = None) -> Flask:
    """Application factory creating the Flask app and binding API routes."""
    app = Flask(__name__, static_folder=str(WEB_DIR), static_url_path="")
    system = sys_mgr or RecruitmentSystem()
    app.config["RECRUITMENT_SYSTEM"] = system

    @app.get("/")
    def index():
        return send_from_directory(WEB_DIR, "index.html")

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "engine": "python-flask"})

    @app.get("/api/state")
    def get_state():
        return jsonify(system.snapshot_state())

    @app.post("/api/applicants")
    def create_applicant():
        data = request.get_json(force=True) or {}
        if not data.get("name"):
            return jsonify({"error": "Applicant name is required."}), 400
        applicant = system.add_applicant(data)
        return jsonify({"applicant": applicant.to_dict(), "state": system.snapshot_state()}), 201

    @app.put("/api/applicants/<applicant_id>")
    def edit_applicant(applicant_id: str):
        data = request.get_json(force=True) or {}
        try:
            applicant = system.update_applicant(applicant_id, data)
            return jsonify({"applicant": applicant.to_dict(), "state": system.snapshot_state()})
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 404

    @app.post("/api/parse-resume")
    def api_parse_resume():
        data = request.get_json(force=True) or {}
        text = data.get("text", "")
        if not text.strip():
            return jsonify({"error": "Resume text cannot be empty."}), 400
        return jsonify({"parsed": system.parse_resume(text)})

    @app.get("/api/sample-resumes")
    def list_sample_resumes():
        samples = []
        if RESUMES_DIR.exists():
            for f in sorted(RESUMES_DIR.glob("*.txt")):
                samples.append({"filename": f.name, "content": f.read_text(encoding="utf-8")})
        return jsonify({"samples": samples})

    @app.post("/api/employers")
    def create_employer():
        data = request.get_json(force=True) or {}
        if not data.get("company_name"):
            return jsonify({"error": "Company name is required."}), 400
        employer = system.add_employer(data)
        return jsonify({"employer": employer.to_dict(), "state": system.snapshot_state()}), 201

    @app.put("/api/employers/<employer_id>")
    def edit_employer(employer_id: str):
        data = request.get_json(force=True) or {}
        try:
            employer = system.update_employer(employer_id, data)
            return jsonify({"employer": employer.to_dict(), "state": system.snapshot_state()})
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 404

    @app.post("/api/jobs")
    def create_job():
        data = request.get_json(force=True) or {}
        if not data.get("title"):
            return jsonify({"error": "Job title is required."}), 400
        job = system.add_job(data)
        return jsonify({"job": job.to_dict(), "state": system.snapshot_state()}), 201

    @app.post("/api/scrape-jobs")
    def api_scrape_jobs():
        data = request.get_json(silent=True) or {}
        raw_urls = data.get("urls")
        urls: list[str] = []
        if isinstance(raw_urls, list):
            urls = [str(u).strip() for u in raw_urls if str(u).strip()]
        elif isinstance(raw_urls, str):
            urls = [u.strip() for u in raw_urls.replace(",", "\n").splitlines() if u.strip()]
        single_url = data.get("url")
        result = system.scrape_and_import_jobs(url=single_url, urls=urls or None)
        return jsonify({**result, "state": system.snapshot_state()})

    @app.get("/api/match/job/<job_id>")
    def match_job(job_id: str):
        eligible_only = request.args.get("eligible_only", "false").lower() == "true"
        try:
            ranked = system.rank_for_job(job_id, eligible_only=eligible_only)
            return jsonify({"job_id": job_id, "ranked_candidates": ranked})
        except KeyError as exc:
            return jsonify({"error": str(exc)}), 404

    @app.post("/api/applications")
    def create_application():
        data = request.get_json(force=True) or {}
        try:
            apl = system.submit_application(
                applicant_id=data["applicant_id"], job_id=data["job_id"]
            )
            return jsonify(
                {"application": system.enrich_application(apl), "state": system.snapshot_state()}
            ), 201
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

    @app.post("/api/queue/screen-next")
    def screen_next():
        data = request.get_json(silent=True) or {}
        next_status = data.get("status", "Screening")
        try:
            processed = system.process_next_in_queue(next_status=next_status)
            if not processed:
                return jsonify({"message": "Screening queue is empty.", "state": system.snapshot_state()})
            return jsonify({"processed": processed, "state": system.snapshot_state()})
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

    @app.patch("/api/applications/<application_id>/status")
    def change_status(application_id: str):
        data = request.get_json(force=True) or {}
        try:
            updated = system.update_application_status(application_id, data.get("status", ""))
            return jsonify({"application": updated, "state": system.snapshot_state()})
        except (KeyError, ValueError) as exc:
            return jsonify({"error": str(exc)}), 400

    @app.post("/api/undo")
    def api_undo():
        undone = system.undo_last_action()
        if not undone:
            return jsonify({"message": "Nothing to undo.", "state": system.snapshot_state()})
        return jsonify({"undone": undone, "state": system.snapshot_state()})

    @app.post("/api/reports/generate")
    def api_generate_reports():
        result = system.generate_reports(output_dir=REPORTS_DIR)
        return jsonify(result)

    @app.get("/api/reports/download/<filename>")
    def download_report(filename: str):
        allowed = {
            "applicant_report.csv",
            "applicant_report.txt",
            "job_report.csv",
            "job_report.txt",
        }
        if filename not in allowed:
            return jsonify({"error": "Invalid report file."}), 400
        target = REPORTS_DIR / filename
        if not target.exists():
            system.generate_reports(output_dir=REPORTS_DIR)
        return send_file(target, as_attachment=True)

    return app


def run_server(
    host: str = "127.0.0.1", port: int = 5000, sys_mgr: Optional[RecruitmentSystem] = None
) -> None:
    app = create_app(sys_mgr=sys_mgr)
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    run_server()
