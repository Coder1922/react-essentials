"""
Unit and integration tests for Group 7 — Recruitment & Employee Skill Analytics System.
Compatible with both `python -m unittest` and `pytest`.
Covers OOP models, HashRegistry, ScreeningQueue, CandidatePriorityQueue,
ActionHistoryStack, Regex parser, BeautifulSoup scraper, set-based matcher,
Pandas/NumPy analytics, CSV/TXT reports, and Flask API endpoints.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.app import create_app
from src.data_structures import (
    ActionHistoryStack,
    CandidatePriorityQueue,
    HashRegistry,
    HistoryAction,
    ScreeningQueue,
)
from src.matcher import rank_candidates_for_job
from src.parser_scraper import parse_resume_text, scrape_job_portal, scrape_multiple_portals
from src.system import RecruitmentSystem


class TestRecruitmentSystem(unittest.TestCase):
    def test_data_structures(self) -> None:
        # HashRegistry O(1) lookup
        reg: HashRegistry[str] = HashRegistry("test")
        reg.put("A1", "Alice")
        self.assertEqual(reg.get("A1"), "Alice")
        self.assertTrue(reg.contains("A1"))

        # ScreeningQueue FIFO (deque)
        q = ScreeningQueue()
        q.enqueue("APL-1")
        q.enqueue("APL-2")
        self.assertEqual(q.dequeue(), "APL-1")
        self.assertEqual(q.dequeue(), "APL-2")
        self.assertIsNone(q.dequeue())

        # CandidatePriorityQueue Max-Heap (heapq)
        pq = CandidatePriorityQueue()
        pq.push(65.0, {"id": "low"})
        pq.push(94.5, {"id": "high"})
        pq.push(80.0, {"id": "mid"})
        ranked = pq.drain_ranked()
        self.assertEqual([r["id"] for r in ranked], ["high", "mid", "low"])

        # ActionHistoryStack LIFO (list)
        st = ActionHistoryStack()
        st.push(HistoryAction("EDIT", "APP-1", {}, "first", "t1"))
        st.push(HistoryAction("EDIT", "APP-1", {}, "second", "t2"))
        self.assertEqual(st.pop().description, "second")
        self.assertEqual(st.pop().description, "first")

    def test_regex_parser_and_scraper(self) -> None:
        sample = (ROOT / "data" / "resumes" / "priya_nair.txt").read_text(encoding="utf-8")
        parsed = parse_resume_text(sample)
        self.assertEqual(parsed["email"], "priya.nair.ml@outlook.com")
        self.assertIn("+91 91234 56789", parsed["phone"])
        self.assertEqual(parsed["experience_years"], 4.0)
        self.assertEqual(parsed["education"], "Master")
        self.assertIn("python", parsed["skills"])
        self.assertIn("machine learning", parsed["skills"])

        scraped = scrape_job_portal(url=None)
        self.assertEqual(scraped["count"], 4)
        self.assertEqual(scraped["jobs"][0].job_id, "WEB-101")

        multi = scrape_multiple_portals()
        self.assertEqual(multi["count"], 7)
        self.assertEqual(len(multi["sources"]), 2)

    def test_matcher_and_undo_and_reports(self) -> None:
        sys_mgr = RecruitmentSystem()
        job = sys_mgr.jobs.get("JOB-101")
        self.assertIsNotNone(job)
        ranked = rank_candidates_for_job(job, sys_mgr.applicants.all())
        self.assertEqual(len(ranked), len(sys_mgr.applicants))
        self.assertGreaterEqual(ranked[0]["score"], ranked[-1]["score"])

        # Edit applicant -> Undo via LIFO stack
        orig_exp = sys_mgr.applicants.get("APP-001").experience_years
        sys_mgr.update_applicant("APP-001", {"experience_years": 9.0})
        self.assertEqual(sys_mgr.applicants.get("APP-001").experience_years, 9.0)
        sys_mgr.undo_last_action()
        self.assertEqual(sys_mgr.applicants.get("APP-001").experience_years, orig_exp)

        # FIFO Screening -> Undo restores to front of queue
        first_in_q = sys_mgr.screening_queue.peek()
        screened = sys_mgr.process_next_in_queue("Screening")
        self.assertIsNotNone(screened)
        self.assertEqual(screened["application_id"], first_in_q)
        sys_mgr.undo_last_action()
        self.assertEqual(sys_mgr.screening_queue.peek(), first_in_q)

        # Analytics & Reports
        analytics = sys_mgr.get_analytics()
        self.assertGreaterEqual(analytics["counts"]["applicants"], 6)
        self.assertGreater(analytics["offered_salary_stats"]["mean"], 0)

        with tempfile.TemporaryDirectory() as tmp:
            rep = sys_mgr.generate_reports(output_dir=tmp)
            self.assertTrue(Path(rep["applicant_report"]["csv_path"]).exists())
            self.assertTrue(Path(rep["applicant_report"]["txt_path"]).exists())
            self.assertTrue(Path(rep["job_report"]["csv_path"]).exists())
            self.assertTrue(Path(rep["job_report"]["txt_path"]).exists())

    def test_flask_api_endpoints(self) -> None:
        app = create_app()
        client = app.test_client()

        with client.get("/") as res:
            self.assertEqual(res.status_code, 200)
        with client.get("/api/health") as res:
            self.assertEqual(res.status_code, 200)

        state_res = client.get("/api/state")
        self.assertEqual(state_res.status_code, 200)
        self.assertGreaterEqual(len(state_res.get_json()["applicants"]), 6)

        parse_res = client.post(
            "/api/parse-resume",
            json={
                "text": "Jane Doe\njane.doe@example.com\n+91 9876543210\n3 years experience in Python, SQL"
            },
        )
        self.assertEqual(parse_res.status_code, 200)
        self.assertEqual(parse_res.get_json()["parsed"]["email"], "jane.doe@example.com")

        emp_res = client.post(
            "/api/employers",
            json={"company_name": "VectorForge AI", "industry": "AI", "location": "Pune"},
        )
        self.assertEqual(emp_res.status_code, 201)
        emp_id = emp_res.get_json()["employer"]["employer_id"]
        upd_emp = client.put(f"/api/employers/{emp_id}", json={"location": "Remote"})
        self.assertEqual(upd_emp.status_code, 200)
        self.assertEqual(upd_emp.get_json()["employer"]["location"], "Remote")

        scrape_res = client.post("/api/scrape-jobs", json={})
        self.assertEqual(scrape_res.status_code, 200)
        self.assertEqual(scrape_res.get_json()["found"], 7)

        match_res = client.get("/api/match/job/JOB-101")
        self.assertEqual(match_res.status_code, 200)
        self.assertGreaterEqual(len(match_res.get_json()["ranked_candidates"]), 6)


if __name__ == "__main__":
    unittest.main()
