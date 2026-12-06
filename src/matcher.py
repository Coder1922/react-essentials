"""
=============================================================================
Module: matcher.py
Owner: Team Member 3 (Set-Based Matching Engine & Priority Ranking)
Purpose:
    Computes compatibility scores between Applicants and JobVacancies using
    Python `set` intersection (`required_skills.intersection(applicant_skills)`),
    experience threshold checks, and ordinal education filters. Ranks matched
    candidates using CandidatePriorityQueue (heapq max-heap).
=============================================================================
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from src.data_structures import CandidatePriorityQueue
from src.models import Applicant, JobVacancy, education_rank, format_skills


@dataclass
class MatchResult:
    """Detailed breakdown of how well an Applicant fits a JobVacancy."""

    applicant_id: str
    applicant_name: str
    job_id: str
    job_title: str
    company_name: str
    score: float
    eligible: bool
    matched_skills: list[str]
    missing_skills: list[str]
    experience_met: bool
    education_met: bool
    experience_years: float
    education: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "applicant_id": self.applicant_id,
            "applicant_name": self.applicant_name,
            "job_id": self.job_id,
            "job_title": self.job_title,
            "company_name": self.company_name,
            "score": round(self.score, 2),
            "eligible": self.eligible,
            "matched_skills": self.matched_skills,
            "missing_skills": self.missing_skills,
            "experience_met": self.experience_met,
            "education_met": self.education_met,
            "experience_years": self.experience_years,
            "education": self.education,
        }


def evaluate_match(applicant: Applicant, job: JobVacancy) -> MatchResult:
    """
    Evaluate an Applicant against a JobVacancy using weighted scoring:
      - 70 pts: Skill overlap ratio via O(min(|R|, |A|)) set intersection
      - 20 pts: Experience vs minimum requirement
      - 10 pts: Education rank vs minimum requirement
    """
    # COMMENT HIGHLIGHT: Set intersection & difference for O(min(|R|, |A|)) matching
    matched = job.required_skills.intersection(applicant.skills)
    missing = job.required_skills.difference(applicant.skills)

    if job.required_skills:
        skill_ratio = len(matched) / len(job.required_skills)
    else:
        skill_ratio = 1.0
    skill_points = skill_ratio * 70.0

    # Experience component (20 points)
    experience_met = applicant.experience_years >= job.min_experience
    if job.min_experience <= 0 or experience_met:
        exp_points = 20.0
    else:
        exp_points = (applicant.experience_years / job.min_experience) * 20.0

    # Education component (10 points)
    app_edu_rank = education_rank(applicant.education)
    req_edu_rank = education_rank(job.min_education)
    education_met = app_edu_rank >= req_edu_rank
    edu_points = 10.0 if education_met else max(0.0, (app_edu_rank / req_edu_rank) * 5.0)

    total_score = round(min(100.0, skill_points + exp_points + edu_points), 2)
    eligible = experience_met and education_met and len(matched) > 0

    return MatchResult(
        applicant_id=applicant.applicant_id,
        applicant_name=applicant.name,
        job_id=job.job_id,
        job_title=job.title,
        company_name=job.company_name,
        score=total_score,
        eligible=eligible,
        matched_skills=format_skills(matched),
        missing_skills=format_skills(missing),
        experience_met=experience_met,
        education_met=education_met,
        experience_years=applicant.experience_years,
        education=applicant.education,
    )


def rank_candidates_for_job(
    job: JobVacancy,
    applicants: list[Applicant],
    eligible_only: bool = False,
) -> list[dict[str, Any]]:
    """
    Score all applicants for `job` and rank them using CandidatePriorityQueue
    (heapq max-heap) so the highest match score is popped first.
    """
    pq = CandidatePriorityQueue()
    for applicant in applicants:
        result = evaluate_match(applicant, job)
        if eligible_only and not result.eligible:
            continue
        pq.push(result.score, result.to_dict())

    return pq.drain_ranked()


def recommend_jobs_for_applicant(
    applicant: Applicant, jobs: list[JobVacancy]
) -> list[dict[str, Any]]:
    """Rank all open JobVacancies for a given Applicant using CandidatePriorityQueue."""
    pq = CandidatePriorityQueue()
    for job in jobs:
        result = evaluate_match(applicant, job)
        pq.push(result.score, result.to_dict())
    return pq.drain_ranked()
