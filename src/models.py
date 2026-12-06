"""
=============================================================================
Module: models.py
Owner: Team Member 1 (OOP & Core Entities)
Purpose:
    Defines encapsulated domain models for Applicant, Employer, JobVacancy,
    and Application. Skills are normalized and stored as Python `set` objects
    to enable O(1) membership checks and fast set intersection matching.
=============================================================================
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Iterable

# Ordered education hierarchy used for minimum qualification filtering.
# O(1) dictionary lookup converts text degrees into comparable numeric levels.
EDUCATION_LEVELS: dict[str, int] = {
    "high school": 1,
    "diploma": 2,
    "associate": 2,
    "bachelor": 3,
    "b.tech": 3,
    "b.e": 3,
    "b.sc": 3,
    "bca": 3,
    "master": 4,
    "m.tech": 4,
    "m.sc": 4,
    "mca": 4,
    "mba": 4,
    "phd": 5,
    "doctorate": 5,
}

VALID_STATUSES: tuple[str, ...] = (
    "Pending",
    "Screening",
    "Shortlisted",
    "Interviewing",
    "Offered",
    "Rejected",
)


def normalize_skills(skills: Iterable[str]) -> set[str]:
    """Normalize skills into a lowercase-trimmed set for O(1) lookup & intersection."""
    # COMMENT HIGHLIGHT: Storing skills in a `set` removes duplicates automatically
    # and enables O(min(|A|, |B|)) set intersection in matcher.py.
    return {s.strip().lower() for s in skills if s and s.strip()}


def format_skills(skills: set[str]) -> list[str]:
    """Return sorted title-friendly skill strings for UI & CSV presentation."""
    special_cases = {
        "sql": "SQL",
        "html": "HTML",
        "css": "CSS",
        "nlp": "NLP",
        "git": "Git",
        "numpy": "NumPy",
        "rest api": "REST API",
        "scikit-learn": "Scikit-Learn",
        "javascript": "JavaScript",
        "ui design": "UI Design",
    }
    return sorted(special_cases.get(s, s.title()) for s in skills)


def education_rank(education: str) -> int:
    """Map an education label to its ordinal rank (default 3 = Bachelor if unknown)."""
    key = (education or "").strip().lower()
    if key in EDUCATION_LEVELS:
        return EDUCATION_LEVELS[key]
    for label, rank in EDUCATION_LEVELS.items():
        if label in key:
            return rank
    return 1


@dataclass
class Employer:
    """Represents a hiring organization posting vacancies."""

    employer_id: str
    company_name: str
    industry: str = "Technology"
    location: str = "Remote"
    contact_email: str = ""

    def to_dict(self) -> dict:
        return {
            "employer_id": self.employer_id,
            "company_name": self.company_name,
            "industry": self.industry,
            "location": self.location,
            "contact_email": self.contact_email,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Employer:
        return cls(
            employer_id=data["employer_id"],
            company_name=data["company_name"],
            industry=data.get("industry", "Technology"),
            location=data.get("location", "Remote"),
            contact_email=data.get("contact_email", ""),
        )


@dataclass
class Applicant:
    """
    Represents a job seeker with encapsulated profile attributes and a `set`
    of normalized technical/soft skills for fast matching.
    """

    applicant_id: str
    name: str
    email: str
    phone: str
    education: str
    skills: set[str] = field(default_factory=set)
    experience_years: float = 0.0
    expected_salary: float = 0.0
    location: str = "Remote"
    resume_text: str = ""

    def __post_init__(self) -> None:
        # Ensure skills are always stored as a normalized Python set
        self.skills = normalize_skills(self.skills)
        self.experience_years = max(0.0, float(self.experience_years))
        self.expected_salary = max(0.0, float(self.expected_salary))

    def update_skills(self, new_skills: Iterable[str]) -> None:
        """Replace applicant skills while preserving set normalization."""
        self.skills = normalize_skills(new_skills)

    def to_dict(self) -> dict:
        return {
            "applicant_id": self.applicant_id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "education": self.education,
            "skills": format_skills(self.skills),
            "experience_years": self.experience_years,
            "expected_salary": self.expected_salary,
            "location": self.location,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Applicant:
        return cls(
            applicant_id=data["applicant_id"],
            name=data["name"],
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            education=data.get("education", "Bachelor"),
            skills=normalize_skills(data.get("skills", [])),
            experience_years=float(data.get("experience_years", 0.0)),
            expected_salary=float(data.get("expected_salary", 0.0)),
            location=data.get("location", "Remote"),
            resume_text=data.get("resume_text", ""),
        )


@dataclass
class JobVacancy:
    """
    Represents an open job position with required skill set, minimum
    experience/education thresholds, and offered salary range.
    """

    job_id: str
    title: str
    employer_id: str
    company_name: str
    required_skills: set[str] = field(default_factory=set)
    min_experience: float = 0.0
    min_education: str = "Bachelor"
    salary_min: float = 0.0
    salary_max: float = 0.0
    location: str = "Remote"
    description: str = ""
    source: str = "Internal"

    def __post_init__(self) -> None:
        self.required_skills = normalize_skills(self.required_skills)
        self.min_experience = max(0.0, float(self.min_experience))
        self.salary_min = max(0.0, float(self.salary_min))
        self.salary_max = max(self.salary_min, float(self.salary_max))

    @property
    def midpoint_salary(self) -> float:
        """Return midpoint of offered salary range for NumPy analytics."""
        return (self.salary_min + self.salary_max) / 2.0

    def to_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "title": self.title,
            "employer_id": self.employer_id,
            "company_name": self.company_name,
            "required_skills": format_skills(self.required_skills),
            "min_experience": self.min_experience,
            "min_education": self.min_education,
            "salary_min": self.salary_min,
            "salary_max": self.salary_max,
            "midpoint_salary": self.midpoint_salary,
            "location": self.location,
            "description": self.description,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, data: dict) -> JobVacancy:
        return cls(
            job_id=data["job_id"],
            title=data["title"],
            employer_id=data.get("employer_id", "EMP-WEB"),
            company_name=data.get("company_name", "External Employer"),
            required_skills=normalize_skills(data.get("required_skills", [])),
            min_experience=float(data.get("min_experience", 0.0)),
            min_education=data.get("min_education", "Bachelor"),
            salary_min=float(data.get("salary_min", 0.0)),
            salary_max=float(data.get("salary_max", 0.0)),
            location=data.get("location", "Remote"),
            description=data.get("description", ""),
            source=data.get("source", "Internal"),
        )


@dataclass
class Application:
    """
    Links an Applicant to a JobVacancy and tracks HR screening status
    and computed match score.
    """

    application_id: str
    applicant_id: str
    job_id: str
    status: str = "Pending"
    match_score: float = 0.0
    submitted_at: str = field(
        default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )

    def set_status(self, new_status: str) -> None:
        if new_status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{new_status}'. Choose from {VALID_STATUSES}.")
        self.status = new_status

    def to_dict(self) -> dict:
        return {
            "application_id": self.application_id,
            "applicant_id": self.applicant_id,
            "job_id": self.job_id,
            "status": self.status,
            "match_score": round(self.match_score, 2),
            "submitted_at": self.submitted_at,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Application:
        return cls(
            application_id=data["application_id"],
            applicant_id=data["applicant_id"],
            job_id=data["job_id"],
            status=data.get("status", "Pending"),
            match_score=float(data.get("match_score", 0.0)),
            submitted_at=data.get(
                "submitted_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ),
        )
