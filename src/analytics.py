"""
=============================================================================
Module: analytics.py
Owner: Team Member 4 (Pandas & NumPy Statistical Analytics)
Purpose:
    Converts system domain objects (Applicant, JobVacancy, Application) into
    Pandas DataFrames and uses NumPy vectorized operations to compute:
      - Top in-demand job skills vs applicant skill supply
      - Salary statistics (mean, median, min, max, std via NumPy)
      - Applicant-to-job ratios and qualification distributions
      - Experience & match score distributions
=============================================================================
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.models import Applicant, Application, JobVacancy, format_skills


def build_dataframes(
    applicants: list[Applicant],
    jobs: list[JobVacancy],
    applications: list[Application],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Convert entity lists into structured Pandas DataFrames."""
    app_rows = [a.to_dict() for a in applicants]
    job_rows = [j.to_dict() for j in jobs]
    apl_rows = [ap.to_dict() for ap in applications]

    df_applicants = pd.DataFrame(app_rows)
    df_jobs = pd.DataFrame(job_rows)
    df_applications = pd.DataFrame(apl_rows)
    return df_applicants, df_jobs, df_applications


def _numpy_summary(values: list[float] | pd.Series) -> dict[str, float]:
    """Compute descriptive statistics using NumPy on a numeric sequence."""
    arr = np.asarray(list(values), dtype=float)
    if arr.size == 0:
        return {"mean": 0.0, "median": 0.0, "min": 0.0, "max": 0.0, "std": 0.0}
    # COMMENT HIGHLIGHT: NumPy vectorized aggregations (ddof=0 population std)
    return {
        "mean": round(float(np.mean(arr)), 2),
        "median": round(float(np.median(arr)), 2),
        "min": round(float(np.min(arr)), 2),
        "max": round(float(np.max(arr)), 2),
        "std": round(float(np.std(arr)), 2),
    }


def compute_skill_demand(
    applicants: list[Applicant], jobs: list[JobVacancy], top_n: int = 10
) -> list[dict[str, Any]]:
    """
    Use Pandas explode + value_counts to compute top in-demand skills across
    job vacancies alongside candidate supply counts and skill gap.
    """
    demand_list: list[str] = []
    for job in jobs:
        demand_list.extend(format_skills(job.required_skills))

    supply_list: list[str] = []
    for app in applicants:
        supply_list.extend(format_skills(app.skills))

    demand_counts = (
        pd.Series(demand_list, dtype="object").value_counts()
        if demand_list
        else pd.Series(dtype="int64")
    )
    supply_counts = (
        pd.Series(supply_list, dtype="object").value_counts()
        if supply_list
        else pd.Series(dtype="int64")
    )

    all_skills = sorted(
        set(demand_counts.index).union(set(supply_counts.index)),
        key=lambda s: (-int(demand_counts.get(s, 0)), -int(supply_counts.get(s, 0)), s),
    )

    results: list[dict[str, Any]] = []
    for skill in all_skills[:top_n]:
        d_count = int(demand_counts.get(skill, 0))
        s_count = int(supply_counts.get(skill, 0))
        results.append(
            {
                "skill": skill,
                "job_demand": d_count,
                "applicant_supply": s_count,
                "gap": d_count - s_count,
            }
        )
    return results


def compute_system_analytics(
    applicants: list[Applicant],
    jobs: list[JobVacancy],
    applications: list[Application],
) -> dict[str, Any]:
    """Run full Pandas & NumPy analytics pipeline and return JSON-safe summary."""
    df_app, df_job, df_apl = build_dataframes(applicants, jobs, applications)

    num_applicants = len(df_app)
    num_jobs = len(df_job)
    num_applications = len(df_apl)

    applicant_to_job_ratio = (
        round(num_applicants / num_jobs, 2) if num_jobs > 0 else 0.0
    )
    applications_per_job = (
        round(num_applications / num_jobs, 2) if num_jobs > 0 else 0.0
    )

    # Salary statistics via NumPy
    offered_salary_stats = (
        _numpy_summary(df_job["midpoint_salary"])
        if not df_job.empty
        else _numpy_summary([])
    )
    expected_salary_stats = (
        _numpy_summary(df_app["expected_salary"])
        if not df_app.empty
        else _numpy_summary([])
    )
    experience_stats = (
        _numpy_summary(df_app["experience_years"])
        if not df_app.empty
        else _numpy_summary([])
    )
    match_score_stats = (
        _numpy_summary(df_apl["match_score"])
        if not df_apl.empty
        else _numpy_summary([])
    )

    # Qualification & application status distributions via Pandas value_counts
    qualification_dist = (
        {str(k): int(v) for k, v in df_app["education"].value_counts().items()}
        if not df_app.empty
        else {}
    )
    status_dist = (
        {str(k): int(v) for k, v in df_apl["status"].value_counts().items()}
        if not df_apl.empty
        else {}
    )
    location_dist = (
        {str(k): int(v) for k, v in df_job["location"].value_counts().items()}
        if not df_job.empty
        else {}
    )

    top_skills = compute_skill_demand(applicants, jobs, top_n=10)

    return {
        "counts": {
            "applicants": num_applicants,
            "jobs": num_jobs,
            "applications": num_applications,
            "applicant_to_job_ratio": applicant_to_job_ratio,
            "applications_per_job": applications_per_job,
        },
        "offered_salary_stats": offered_salary_stats,
        "expected_salary_stats": expected_salary_stats,
        "experience_stats": experience_stats,
        "match_score_stats": match_score_stats,
        "top_skills": top_skills,
        "qualification_distribution": qualification_dist,
        "application_status_distribution": status_dist,
        "job_location_distribution": location_dist,
    }
