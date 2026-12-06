"""
=============================================================================
Module: system.py
Owner: Shared Coordinator Service (Integrating Member 1-4 Modules)
Purpose:
    Provides the RecruitmentSystem facade that wires together:
      - HashRegistry (Hash Map) for O(1) entity lookups
      - ScreeningQueue (deque) for FIFO HR screening
      - ActionHistoryStack (list) for LIFO Undo rollback
      - Regex parser & BeautifulSoup scraper
      - Set-based matching + heapq ranking
      - Pandas/NumPy analytics & CSV/TXT reporting
=============================================================================
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from src.analytics import compute_system_analytics
from src.data_structures import (
    ActionHistoryStack,
    HashRegistry,
    HistoryAction,
    ScreeningQueue,
)
from src.matcher import evaluate_match, rank_candidates_for_job, recommend_jobs_for_applicant
from src.models import (
    Applicant,
    Application,
    Employer,
    JobVacancy,
    VALID_STATUSES,
    normalize_skills,
)
from src.parser_scraper import parse_resume_text, scrape_multiple_portals
from src.reports import (
    build_applicant_report_rows,
    build_job_report_rows,
    export_applicant_reports,
    export_job_reports,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SEED_PATH = ROOT_DIR / "data" / "seed_data.json"


class RecruitmentSystem:
    """Central application state manager shared by CLI and Flask Web API."""

    def __init__(self, seed_path: str | Path = DEFAULT_SEED_PATH) -> None:
        self.employers: HashRegistry[Employer] = HashRegistry("Employers")
        self.applicants: HashRegistry[Applicant] = HashRegistry("Applicants")
        self.jobs: HashRegistry[JobVacancy] = HashRegistry("Jobs")
        self.applications: HashRegistry[Application] = HashRegistry("Applications")

        self.screening_queue = ScreeningQueue()
        self.undo_stack = ActionHistoryStack(max_size=50)
        self._load_seed(Path(seed_path))

    def _now(self) -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _load_seed(self, path: Path) -> None:
        if not path.exists():
            return
        data = json.loads(path.read_text(encoding="utf-8"))

        for emp in data.get("employers", []):
            obj = Employer.from_dict(emp)
            self.employers.put(obj.employer_id, obj)

        for job in data.get("jobs", []):
            obj = JobVacancy.from_dict(job)
            self.jobs.put(obj.job_id, obj)

        for app in data.get("applicants", []):
            obj = Applicant.from_dict(app)
            self.applicants.put(obj.applicant_id, obj)

        for apl in data.get("applications", []):
            obj = Application.from_dict(apl)
            applicant = self.applicants.get(obj.applicant_id)
            job = self.jobs.get(obj.job_id)
            if applicant and job:
                obj.match_score = evaluate_match(applicant, job).score
            self.applications.put(obj.application_id, obj)
            if obj.status == "Pending":
                self.screening_queue.enqueue(obj.application_id)

    # ------------------------------------------------------------------
    # Applicant CRUD & Resume Regex Parsing
    # ------------------------------------------------------------------
    def _next_applicant_id(self) -> str:
        num = len(self.applicants) + 1
        while self.applicants.contains(f"APP-{num:03d}"):
            num += 1
        return f"APP-{num:03d}"

    def add_applicant(self, payload: dict[str, Any]) -> Applicant:
        app_id = payload.get("applicant_id") or self._next_applicant_id()
        skills_raw = payload.get("skills", [])
        if isinstance(skills_raw, str):
            skills_raw = [s.strip() for s in skills_raw.split(",") if s.strip()]

        applicant = Applicant(
            applicant_id=app_id,
            name=str(payload["name"]).strip(),
            email=str(payload.get("email", "")).strip(),
            phone=str(payload.get("phone", "")).strip(),
            education=str(payload.get("education", "Bachelor")).strip(),
            skills=normalize_skills(skills_raw),
            experience_years=float(payload.get("experience_years", 0.0)),
            expected_salary=float(payload.get("expected_salary", 0.0)),
            location=str(payload.get("location", "Remote")).strip(),
            resume_text=str(payload.get("resume_text", "")),
        )
        self.applicants.put(app_id, applicant)
        self.undo_stack.push(
            HistoryAction(
                action_type="ADD_APPLICANT",
                target_id=app_id,
                previous_state={},
                description=f"Registered applicant {applicant.name} ({app_id})",
                timestamp=self._now(),
            )
        )
        return applicant

    def update_applicant(self, applicant_id: str, updates: dict[str, Any]) -> Applicant:
        applicant = self.applicants.get(applicant_id)
        if not applicant:
            raise KeyError(f"Applicant '{applicant_id}' not found.")

        previous = applicant.to_dict()
        if "name" in updates and updates["name"]:
            applicant.name = str(updates["name"]).strip()
        if "email" in updates:
            applicant.email = str(updates["email"]).strip()
        if "phone" in updates:
            applicant.phone = str(updates["phone"]).strip()
        if "education" in updates and updates["education"]:
            applicant.education = str(updates["education"]).strip()
        if "experience_years" in updates:
            applicant.experience_years = max(0.0, float(updates["experience_years"]))
        if "expected_salary" in updates:
            applicant.expected_salary = max(0.0, float(updates["expected_salary"]))
        if "location" in updates:
            applicant.location = str(updates["location"]).strip()
        if "skills" in updates:
            raw = updates["skills"]
            if isinstance(raw, str):
                raw = [s.strip() for s in raw.split(",") if s.strip()]
            applicant.update_skills(raw)

        # Refresh match scores for applications owned by this applicant
        for apl in self.applications.all():
            if apl.applicant_id == applicant_id:
                job = self.jobs.get(apl.job_id)
                if job:
                    apl.match_score = evaluate_match(applicant, job).score

        self.undo_stack.push(
            HistoryAction(
                action_type="UPDATE_APPLICANT",
                target_id=applicant_id,
                previous_state=previous,
                description=f"Edited profile for {applicant.name} ({applicant_id})",
                timestamp=self._now(),
            )
        )
        return applicant

    def parse_resume(self, text: str) -> dict[str, Any]:
        return parse_resume_text(text)

    # ------------------------------------------------------------------
    # Employers, Job Vacancies & BeautifulSoup Multi-Portal Scraping
    # ------------------------------------------------------------------
    def _next_employer_id(self) -> str:
        num = len(self.employers) + 1
        while self.employers.contains(f"EMP-{num:02d}"):
            num += 1
        return f"EMP-{num:02d}"

    def add_employer(self, payload: dict[str, Any]) -> Employer:
        emp_id = payload.get("employer_id") or self._next_employer_id()
        employer = Employer(
            employer_id=emp_id,
            company_name=str(payload["company_name"]).strip(),
            industry=str(payload.get("industry", "Technology")).strip(),
            location=str(payload.get("location", "Remote")).strip(),
            contact_email=str(payload.get("contact_email", "")).strip(),
        )
        self.employers.put(emp_id, employer)
        return employer

    def update_employer(self, employer_id: str, updates: dict[str, Any]) -> Employer:
        employer = self.employers.get(employer_id)
        if not employer:
            raise KeyError(f"Employer '{employer_id}' not found.")
        if "company_name" in updates and updates["company_name"]:
            employer.company_name = str(updates["company_name"]).strip()
        if "industry" in updates and updates["industry"]:
            employer.industry = str(updates["industry"]).strip()
        if "location" in updates and updates["location"]:
            employer.location = str(updates["location"]).strip()
        if "contact_email" in updates:
            employer.contact_email = str(updates["contact_email"]).strip()
        return employer

    def _next_job_id(self) -> str:
        num = 101 + len(self.jobs)
        while self.jobs.contains(f"JOB-{num}"):
            num += 1
        return f"JOB-{num}"

    def add_job(self, payload: dict[str, Any]) -> JobVacancy:
        job_id = payload.get("job_id") or self._next_job_id()
        skills_raw = payload.get("required_skills", [])
        if isinstance(skills_raw, str):
            skills_raw = [s.strip() for s in skills_raw.split(",") if s.strip()]

        emp_id = str(payload.get("employer_id", "")).strip()
        company_name = str(payload.get("company_name", "")).strip()
        if emp_id and self.employers.contains(emp_id):
            emp_obj = self.employers.get(emp_id)
            if emp_obj and not company_name:
                company_name = emp_obj.company_name
        elif company_name and not emp_id:
            existing = next(
                (e for e in self.employers.all() if e.company_name.lower() == company_name.lower()),
                None,
            )
            if existing:
                emp_id = existing.employer_id
            else:
                new_emp = self.add_employer(
                    {
                        "company_name": company_name,
                        "location": str(payload.get("location", "Remote")).strip(),
                    }
                )
                emp_id = new_emp.employer_id

        job = JobVacancy(
            job_id=job_id,
            title=str(payload["title"]).strip(),
            employer_id=emp_id or "EMP-01",
            company_name=company_name or "Partner Corp",
            required_skills=normalize_skills(skills_raw),
            min_experience=float(payload.get("min_experience", 0.0)),
            min_education=str(payload.get("min_education", "Bachelor")).strip(),
            salary_min=float(payload.get("salary_min", 500000.0)),
            salary_max=float(payload.get("salary_max", 800000.0)),
            location=str(payload.get("location", "Remote")).strip(),
            description=str(payload.get("description", "")).strip(),
            source=str(payload.get("source", "Manual Entry")),
        )
        self.jobs.put(job_id, job)
        return job

    def scrape_and_import_jobs(
        self, url: Optional[str] = None, urls: Optional[list[str]] = None
    ) -> dict[str, Any]:
        target_urls = list(urls or [])
        if url and url.strip():
            target_urls.append(url.strip())

        result = scrape_multiple_portals(urls=target_urls or None)
        imported = 0
        for job in result["jobs"]:
            if not self.jobs.contains(job.job_id):
                imported += 1
            # Ensure scraped employer is also tracked in Employers HashRegistry
            if not self.employers.contains(job.employer_id):
                self.employers.put(
                    job.employer_id,
                    Employer(
                        employer_id=job.employer_id,
                        company_name=job.company_name,
                        industry="Tech & Analytics",
                        location=job.location,
                        contact_email=f"careers@{job.company_name.lower().replace(' ', '')}.com",
                    ),
                )
            self.jobs.put(job.job_id, job)
        return {
            "source": result["source"],
            "sources": result["sources"],
            "warning": result["warning"],
            "found": result["count"],
            "newly_imported": imported,
            "jobs": [j.to_dict() for j in result["jobs"]],
        }

    # ------------------------------------------------------------------
    # Applications, FIFO Screening Queue, & LIFO Undo Stack
    # ------------------------------------------------------------------
    def submit_application(self, applicant_id: str, job_id: str) -> Application:
        applicant = self.applicants.get(applicant_id)
        job = self.jobs.get(job_id)
        if not applicant:
            raise KeyError(f"Applicant '{applicant_id}' not found.")
        if not job:
            raise KeyError(f"Job '{job_id}' not found.")

        num = len(self.applications) + 1
        while self.applications.contains(f"APL-{num:03d}"):
            num += 1
        apl_id = f"APL-{num:03d}"

        score = evaluate_match(applicant, job).score
        application = Application(
            application_id=apl_id,
            applicant_id=applicant_id,
            job_id=job_id,
            status="Pending",
            match_score=score,
        )
        self.applications.put(apl_id, application)
        self.screening_queue.enqueue(apl_id)
        return application

    def process_next_in_queue(self, next_status: str = "Screening") -> Optional[dict[str, Any]]:
        if next_status not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{next_status}'.")
        apl_id = self.screening_queue.dequeue()
        if not apl_id:
            return None
        apl = self.applications.get(apl_id)
        if not apl:
            return None

        prev_status = apl.status
        apl.set_status(next_status)
        self.undo_stack.push(
            HistoryAction(
                action_type="SCREEN_NEXT",
                target_id=apl_id,
                previous_state={"status": prev_status, "requeue": True},
                description=f"Dequeued {apl_id} -> {next_status}",
                timestamp=self._now(),
            )
        )
        return self.enrich_application(apl)

    def update_application_status(self, application_id: str, new_status: str) -> dict[str, Any]:
        apl = self.applications.get(application_id)
        if not apl:
            raise KeyError(f"Application '{application_id}' not found.")
        prev_status = apl.status
        apl.set_status(new_status)
        self.undo_stack.push(
            HistoryAction(
                action_type="UPDATE_STATUS",
                target_id=application_id,
                previous_state={"status": prev_status},
                description=f"Status {application_id}: {prev_status} -> {new_status}",
                timestamp=self._now(),
            )
        )
        return self.enrich_application(apl)

    def undo_last_action(self) -> Optional[dict[str, Any]]:
        action = self.undo_stack.pop()
        if not action:
            return None

        if action.action_type == "ADD_APPLICANT":
            self.applicants.remove(action.target_id)
        elif action.action_type == "UPDATE_APPLICANT":
            restored = Applicant.from_dict(action.previous_state)
            self.applicants.put(restored.applicant_id, restored)
        elif action.action_type in ("UPDATE_STATUS", "SCREEN_NEXT"):
            apl = self.applications.get(action.target_id)
            if apl:
                apl.set_status(action.previous_state["status"])
                if action.previous_state.get("requeue"):
                    self.screening_queue.requeue_front(apl.application_id)

        return {
            "undone_action": action.action_type,
            "target_id": action.target_id,
            "description": action.description,
        }

    def enrich_application(self, apl: Application) -> dict[str, Any]:
        app = self.applicants.get(apl.applicant_id)
        job = self.jobs.get(apl.job_id)
        data = apl.to_dict()
        data["applicant_name"] = app.name if app else apl.applicant_id
        data["job_title"] = job.title if job else apl.job_id
        data["company_name"] = job.company_name if job else ""
        return data

    # ------------------------------------------------------------------
    # Matching, Analytics & Reporting Facade
    # ------------------------------------------------------------------
    def rank_for_job(self, job_id: str, eligible_only: bool = False) -> list[dict[str, Any]]:
        job = self.jobs.get(job_id)
        if not job:
            raise KeyError(f"Job '{job_id}' not found.")
        return rank_candidates_for_job(
            job, self.applicants.all(), eligible_only=eligible_only
        )

    def recommend_for_applicant(self, applicant_id: str) -> list[dict[str, Any]]:
        app = self.applicants.get(applicant_id)
        if not app:
            raise KeyError(f"Applicant '{applicant_id}' not found.")
        return recommend_jobs_for_applicant(app, self.jobs.all())

    def get_analytics(self) -> dict[str, Any]:
        return compute_system_analytics(
            self.applicants.all(), self.jobs.all(), self.applications.all()
        )

    def generate_reports(self, output_dir: Optional[str | Path] = None) -> dict[str, Any]:
        kwargs = {"output_dir": output_dir} if output_dir else {}
        app_paths = export_applicant_reports(
            self.applicants.all(), self.jobs.all(), self.applications.all(), **kwargs
        )
        job_paths = export_job_reports(
            self.applicants.all(), self.jobs.all(), self.applications.all(), **kwargs
        )
        return {
            "applicant_report": app_paths,
            "job_report": job_paths,
            "applicant_rows": build_applicant_report_rows(
                self.applicants.all(), self.jobs.all(), self.applications.all()
            ),
            "job_rows": build_job_report_rows(
                self.applicants.all(), self.jobs.all(), self.applications.all()
            ),
        }

    def snapshot_state(self) -> dict[str, Any]:
        """Return full JSON-serializable state for the Web UI."""
        queue_items = []
        for apl_id in self.screening_queue.to_list():
            apl = self.applications.get(apl_id)
            if apl:
                queue_items.append(self.enrich_application(apl))

        return {
            "applicants": [a.to_dict() for a in self.applicants.all()],
            "jobs": [j.to_dict() for j in self.jobs.all()],
            "employers": [e.to_dict() for e in self.employers.all()],
            "applications": [
                self.enrich_application(ap) for ap in self.applications.all()
            ],
            "screening_queue": queue_items,
            "undo_history": self.undo_stack.to_list(),
            "analytics": self.get_analytics(),
            "valid_statuses": list(VALID_STATUSES),
        }
