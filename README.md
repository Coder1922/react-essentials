# Group 7 — Recruitment and Employee Skill Analytics System

A modular Python & static dark-themed web application built for **CA5: Mini Project Development**. It automates applicant registration, regex resume parsing, permitted job portal scraping, set-based skill matching, FIFO HR screening, LIFO Undo rollback, Pandas/NumPy workforce analytics, and CSV/TXT reporting.

---

## Project Structure

```text
Job and Skill Analytics System/
├── src/
│   ├── __init__.py
│   ├── models.py          # Parwez: OOP entities (Applicant, JobVacancy, Employer, Application)
│   ├── data_structures.py # Parwez: HashRegistry, ScreeningQueue (deque), CandidatePriorityQueue (heapq), ActionHistoryStack (list)
│   ├── parser_scraper.py  # Ronit: Regex resume parser (re) & BeautifulSoup multi-portal scraper
│   ├── matcher.py         # Vivan: Set-intersection matching + experience/education filters
│   ├── analytics.py       # Abhishek: Pandas DataFrames & NumPy salary/skill/ratio statistics
│   ├── reports.py         # Abhishek: Applicant-wise & Job-wise CSV + formatted TXT exports
│   ├── system.py          # Rishik: Unified RecruitmentSystem integration facade
│   ├── main.py            # Vivan: Menu-driven terminal CLI
│   └── app.py             # Vivan: Lightweight Flask REST API + static UI server
├── web/
│   ├── index.html         # Navy-dark animated dashboard UI
│   ├── styles.css         # Responsive navy/dark styling & subtle animations
│   └── app.js             # Frontend controller connecting to Python REST API
├── data/
│   ├── seed_data.json     # Seed employers, jobs, applicants, and applications
│   ├── mock_job_portal.html       # Local HTML snapshot 1 for BeautifulSoup
│   ├── mock_job_portal_cloud.html # Local HTML snapshot 2 for BeautifulSoup
│   └── resumes/           # Sample .txt resumes for Regex testing
├── reports/               # Generated applicant_report.{csv,txt} and job_report.{csv,txt}
├── docs/
│   ├── PROJECT_REPORT.md                        # Markdown project report
│   ├── Group7_CA5_Project_Report.docx           # 8-page B&W traditional project report
│   ├── Group7_CA5_Presentation.pptx             # 11-slide light-theme presentation
│   ├── Group7_Presentation_Script_and_Viva_Guide.docx # Speaker script & viva Q&A (Word)
│   └── Group7_Presentation_Script_and_Viva_Guide.pdf  # Speaker script & viva Q&A (PDF)
├── tests/
│   └── test_system.py     # unittest suite covering all modules & API routes
└── requirements.txt
```

---

## Quick Start

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Web Application (Recommended):**
   ```bash
   python src/app.py
   ```
   Then open `http://127.0.0.1:5000` in your browser.

3. **Run the Terminal CLI:**
   ```bash
   python src/main.py
   ```

4. **Run Automated Tests:**
   ```bash
   python -m unittest -v tests/test_system.py
   ```

---

## Team Division (Group 7 — 5 Members)

| Member | Assigned Modules & Files | Key Viva Topics |
| --- | --- | --- |
| **Member 1 (Rishik)** | `src/system.py`, `data/`, `docs/` | Layered system architecture, `RecruitmentSystem` integration facade, sample datasets & project documentation |
| **Member 2 (Parwez)** | `src/models.py`, `src/data_structures.py` | OOP encapsulation, `set` skills, Hash Map $O(1)$ lookup, `deque` FIFO Queue, `heapq` Max-Heap, `list` LIFO Undo Stack |
| **Member 3 (Ronit)** | `src/parser_scraper.py`, `data/mock_job_portal*.html` | Regex extraction (`re`), edge cases, `BeautifulSoup` multi-portal parsing & offline HTML fallback |
| **Member 4 (Vivan)** | `src/matcher.py`, `src/main.py`, `src/app.py`, `web/` | Weighted set-intersection matching, eligibility thresholds, CLI, Flask REST API & responsive Web UI |
| **Member 5 (Abhishek)** | `src/analytics.py`, `src/reports.py`, `tests/test_system.py` | Pandas DataFrame aggregations, NumPy mean/median/std salary stats, CSV/TXT reporting & automated testing |
