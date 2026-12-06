"""
=============================================================================
Module: main.py
Owner: Team Member 3 (Menu-Driven CLI & Application Launcher)
Purpose:
    Provides an interactive terminal CLI demonstrating every rubric module:
      1. Register Applicant (manual or Regex Resume Parser)
      2. List Applicants & Jobs (HashRegistry O(1) lookup)
      3. Scrape Job Portal (BeautifulSoup + local HTML fallback)
      4. Rank Candidates for a Job (Set intersection + heapq Priority Queue)
      5. Process FIFO Screening Queue & LIFO Undo Stack
      6. View Pandas & NumPy Analytics
      7. Export Applicant-wise & Job-wise CSV/TXT Reports
      8. Launch Animated Dark Web Dashboard (Flask server)
=============================================================================
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running directly as `python src/main.py` or `python -m src.main`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.system import RecruitmentSystem


def _print_header() -> None:
    print("\n" + "=" * 68)
    print("  GROUP 7 — RECRUITMENT & EMPLOYEE SKILL ANALYTICS SYSTEM (CLI)")
    print("=" * 68)


def _demo_regex_registration(sys_mgr: RecruitmentSystem) -> None:
    print("\n--- Register Applicant ---")
    mode = input("Parse from resume file/text? (y/n): ").strip().lower()
    if mode == "y":
        default_file = PROJECT_ROOT / "data" / "resumes" / "aarav_sharma.txt"
        path_in = input(f"Resume .txt path [Enter for {default_file.name}]: ").strip()
        target = Path(path_in) if path_in else default_file
        if not target.exists():
            print(f"[!] File not found: {target}")
            return
        text = target.read_text(encoding="utf-8")
        parsed = sys_mgr.parse_resume(text)
        print("Extracted via Regex:", parsed)
        exp_sal = input("Expected Salary [900000]: ").strip() or "900000"
        parsed["expected_salary"] = float(exp_sal)
        applicant = sys_mgr.add_applicant(parsed)
        print(f"[+] Registered {applicant.applicant_id}: {applicant.name}")
    else:
        name = input("Full Name: ").strip()
        email = input("Email: ").strip()
        phone = input("Phone: ").strip()
        education = input("Education (Diploma/Bachelor/Master/PhD): ").strip() or "Bachelor"
        skills = input("Skills (comma-separated): ").strip()
        exp = float(input("Experience (years): ").strip() or "0")
        sal = float(input("Expected Salary: ").strip() or "600000")
        applicant = sys_mgr.add_applicant(
            {
                "name": name,
                "email": email,
                "phone": phone,
                "education": education,
                "skills": skills,
                "experience_years": exp,
                "expected_salary": sal,
            }
        )
        print(f"[+] Registered {applicant.applicant_id}: {applicant.name}")


def _demo_matching(sys_mgr: RecruitmentSystem) -> None:
    print("\nAvailable Jobs:")
    for job in sys_mgr.jobs.all():
        print(f"  {job.job_id}: {job.title} @ {job.company_name}")
    job_id = input("Enter Job ID to rank candidates: ").strip().upper()
    try:
        ranked = sys_mgr.rank_for_job(job_id)
    except KeyError as exc:
        print(f"[!] {exc}")
        return
    print(f"\n--- Candidate Ranking (heapq Max-Heap) for {job_id} ---")
    for idx, r in enumerate(ranked, start=1):
        status = "ELIGIBLE" if r["eligible"] else "FILTERED"
        print(
            f"  #{idx} {r['applicant_name']} ({r['applicant_id']}) -> "
            f"{r['score']}% [{status}] | Matched: {', '.join(r['matched_skills'])}"
        )


def _demo_analytics(sys_mgr: RecruitmentSystem) -> None:
    data = sys_mgr.get_analytics()
    counts = data["counts"]
    sal = data["offered_salary_stats"]
    print("\n--- Pandas & NumPy Analytics ---")
    print(
        f"  Applicants: {counts['applicants']} | Jobs: {counts['jobs']} | "
        f"Applicant/Job Ratio: {counts['applicant_to_job_ratio']}"
    )
    print(
        f"  Offered Salary (NumPy): Mean={sal['mean']:,.0f}, Median={sal['median']:,.0f}, "
        f"Min={sal['min']:,.0f}, Max={sal['max']:,.0f}, Std={sal['std']:,.0f}"
    )
    print("  Top In-Demand Skills:")
    for row in data["top_skills"][:6]:
        print(
            f"    - {row['skill']:<18} Demand={row['job_demand']} | Supply={row['applicant_supply']}"
        )


def run_cli() -> None:
    sys_mgr = RecruitmentSystem()
    while True:
        _print_header()
        print("  1. Register Applicant (Manual / Regex Resume Parser)")
        print("  2. View Applicants & Jobs (Hash Map Registry)")
        print("  3. Scrape Permitted/Local Job Portal (BeautifulSoup)")
        print("  4. Rank Candidates for Job (Set Match + heapq)")
        print("  5. Process Next Application in FIFO Queue (deque)")
        print("  6. Undo Last Action (LIFO Stack)")
        print("  7. View Pandas & NumPy Analytics")
        print("  8. Generate Applicant-wise & Job-wise Reports (CSV + TXT)")
        print("  9. Launch Dark Animated Web Dashboard (http://127.0.0.1:5000)")
        print("  0. Exit")

        choice = input("\nSelect option: ").strip()
        if choice == "1":
            _demo_regex_registration(sys_mgr)
        elif choice == "2":
            print(f"\nApplicants ({len(sys_mgr.applicants)}):")
            for a in sys_mgr.applicants.all():
                print(f"  {a.applicant_id} | {a.name} | {a.education} | {a.experience_years}y")
            print(f"\nJobs ({len(sys_mgr.jobs)}):")
            for j in sys_mgr.jobs.all():
                print(f"  {j.job_id} | {j.title} @ {j.company_name}")
        elif choice == "3":
            url = input("Enter portal URL (or Enter for local HTML snapshot): ").strip()
            res = sys_mgr.scrape_and_import_jobs(url or None)
            print(f"[+] Scraped {res['found']} jobs ({res['newly_imported']} new) from {res['source']}")
            if res["warning"]:
                print(f"    Note: {res['warning']}")
        elif choice == "4":
            _demo_matching(sys_mgr)
        elif choice == "5":
            nxt = sys_mgr.process_next_in_queue("Screening")
            print(f"[+] Screened: {nxt}" if nxt else "[i] Screening queue is empty.")
        elif choice == "6":
            undone = sys_mgr.undo_last_action()
            print(f"[+] Undone: {undone}" if undone else "[i] Undo stack is empty.")
        elif choice == "7":
            _demo_analytics(sys_mgr)
        elif choice == "8":
            out = sys_mgr.generate_reports()
            print("[+] Reports exported:")
            print("    Applicant CSV:", out["applicant_report"]["csv_path"])
            print("    Applicant TXT:", out["applicant_report"]["txt_path"])
            print("    Job CSV      :", out["job_report"]["csv_path"])
            print("    Job TXT      :", out["job_report"]["txt_path"])
        elif choice == "9":
            from src.app import run_server

            print("[*] Starting Web Dashboard at http://127.0.0.1:5000 ...")
            run_server(sys_mgr=sys_mgr)
        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("[!] Invalid option. Please enter 0-9.")


if __name__ == "__main__":
    run_cli()
