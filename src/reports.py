"""
=============================================================================
Module: reports.py
Owner: Team Member 4 (Applicant-wise & Job-wise Report Generation)
Purpose:
    Generates structured applicant-wise and job-wise recruitment reports in
    both CSV (via Pandas DataFrame.to_csv) and human-readable formatted TXT
    files stored inside the `reports/` directory.
=============================================================================
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from src.matcher import rank_candidates_for_job, recommend_jobs_for_applicant
from src.models import Applicant, Application, JobVacancy, format_skills

DEFAULT_REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"


def build_applicant_report_rows(
    applicants: list[Applicant],
    jobs: list[JobVacancy],
    applications: list[Application],
) -> list[dict[str, Any]]:
    """Aggregate each applicant's profile, best job match, and active statuses."""
    apps_by_applicant: dict[str, list[Application]] = {}
    for apl in applications:
        apps_by_applicant.setdefault(apl.applicant_id, []).append(apl)

    rows: list[dict[str, Any]] = []
    for app in applicants:
        ranked_jobs = recommend_jobs_for_applicant(app, jobs)
        best = ranked_jobs[0] if ranked_jobs else None
        app_history = apps_by_applicant.get(app.applicant_id, [])
        status_summary = (
            ", ".join(f"{a.job_id}:{a.status}" for a in app_history)
            if app_history
            else "No Applications"
        )
        rows.append(
            {
                "applicant_id": app.applicant_id,
                "name": app.name,
                "email": app.email,
                "phone": app.phone,
                "education": app.education,
                "experience_years": app.experience_years,
                "expected_salary": int(app.expected_salary),
                "skills": "; ".join(format_skills(app.skills)),
                "best_match_job": f"{best['job_id']} - {best['job_title']}" if best else "N/A",
                "best_match_score": best["score"] if best else 0.0,
                "applications": status_summary,
            }
        )
    return rows


def build_job_report_rows(
    applicants: list[Applicant],
    jobs: list[JobVacancy],
    applications: list[Application],
) -> list[dict[str, Any]]:
    """Aggregate each job's demand, salary bracket, and top-ranked candidate."""
    apps_by_job: dict[str, list[Application]] = {}
    for apl in applications:
        apps_by_job.setdefault(apl.job_id, []).append(apl)

    rows: list[dict[str, Any]] = []
    for job in jobs:
        ranked = rank_candidates_for_job(job, applicants, eligible_only=False)
        eligible_count = sum(1 for r in ranked if r["eligible"])
        top_candidate = ranked[0] if ranked else None
        rows.append(
            {
                "job_id": job.job_id,
                "title": job.title,
                "company": job.company_name,
                "location": job.location,
                "min_education": job.min_education,
                "min_experience": job.min_experience,
                "salary_range": f"{int(job.salary_min)} - {int(job.salary_max)}",
                "required_skills": "; ".join(format_skills(job.required_skills)),
                "total_applicants_applied": len(apps_by_job.get(job.job_id, [])),
                "eligible_candidates": eligible_count,
                "top_candidate": (
                    f"{top_candidate['applicant_name']} ({top_candidate['score']}%)"
                    if top_candidate
                    else "N/A"
                ),
            }
        )
    return rows


def export_applicant_reports(
    applicants: list[Applicant],
    jobs: list[JobVacancy],
    applications: list[Application],
    output_dir: str | Path = DEFAULT_REPORTS_DIR,
) -> dict[str, str]:
    """Export applicant-wise CSV and formatted TXT reports."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    rows = build_applicant_report_rows(applicants, jobs, applications)
    csv_file = out_path / "applicant_report.csv"
    txt_file = out_path / "applicant_report.txt"

    pd.DataFrame(rows).to_csv(csv_file, index=False)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "=" * 78,
        "GROUP 7 — APPLICANT-WISE RECRUITMENT & SKILL ANALYTICS REPORT",
        f"Generated: {timestamp} | Total Applicants: {len(rows)}",
        "=" * 78,
        "",
    ]
    for r in rows:
        lines.extend(
            [
                f"[{r['applicant_id']}] {r['name']} ({r['education']}, {r['experience_years']} yrs)",
                f"  Contact    : {r['email']} | {r['phone']}",
                f"  Expected   : {r['expected_salary']:,} | Skills: {r['skills']}",
                f"  Best Match : {r['best_match_job']} ({r['best_match_score']}%)",
                f"  Statuses   : {r['applications']}",
                "-" * 78,
            ]
        )
    txt_file.write_text("\n".join(lines), encoding="utf-8")

    return {"csv_path": str(csv_file), "txt_path": str(txt_file)}


def export_job_reports(
    applicants: list[Applicant],
    jobs: list[JobVacancy],
    applications: list[Application],
    output_dir: str | Path = DEFAULT_REPORTS_DIR,
) -> dict[str, str]:
    """Export job-wise CSV and formatted TXT reports."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    rows = build_job_report_rows(applicants, jobs, applications)
    csv_file = out_path / "job_report.csv"
    txt_file = out_path / "job_report.txt"

    pd.DataFrame(rows).to_csv(csv_file, index=False)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "=" * 78,
        "GROUP 7 — JOB-WISE VACANCY & CANDIDATE RANKING REPORT",
        f"Generated: {timestamp} | Total Open Jobs: {len(rows)}",
        "=" * 78,
        "",
    ]
    for r in rows:
        lines.extend(
            [
                f"[{r['job_id']}] {r['title']} @ {r['company']} ({r['location']})",
                f"  Criteria   : {r['min_education']}+ | {r['min_experience']}+ yrs | Salary: {r['salary_range']}",
                f"  Skills     : {r['required_skills']}",
                f"  Pipeline   : Applied={r['total_applicants_applied']} | Eligible Pool={r['eligible_candidates']}",
                f"  Top Match  : {r['top_candidate']}",
                "-" * 78,
            ]
        )
    txt_file.write_text("\n".join(lines), encoding="utf-8")

    return {"csv_path": str(csv_file), "txt_path": str(txt_file)}
