# Group 7 — Recruitment and Employee Skill Analytics System

A modular Python & static dark-themed web application built for **CA5: Mini Project Development**. It automates applicant registration, regex resume parsing, permitted job portal scraping, set-based skill matching, FIFO HR screening, LIFO Undo rollback, Pandas/NumPy workforce analytics, and CSV/TXT reporting.

---

## Project Structure

```text
Job and Skill Analytics System/
├── src/
│   ├── __init__.py
│   ├── models.py          # Member 1: OOP entities (Applicant, JobVacancy, Employer, Application)
│   ├── data_structures.py # Member 1: HashRegistry, ScreeningQueue (deque), CandidatePriorityQueue (heapq), ActionHistoryStack (list)
│   ├── parser_scraper.py  # Member 2: Regex resume parser (re) & BeautifulSoup job scraper with local fallback
│   ├── matcher.py         # Member 3: Set-intersection matching + experience/education filters
│   ├── analytics.py       # Member 4: Pandas DataFrames & NumPy salary/skill/ratio statistics
│   ├── reports.py         # Member 4: Applicant-wise & Job-wise CSV + formatted TXT exports
│   ├── system.py          # Unified RecruitmentSystem facade
│   ├── main.py            # Member 3: Menu-driven terminal CLI
│   └── app.py             # Lightweight Flask REST API + static UI server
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

## Team Division (Group 7)

| Member | Assigned Modules | Key Viva Topics |
| --- | --- | --- |
| **Member 1** | `src/models.py`, `src/data_structures.py` | OOP encapsulation, `set` skills, Hash Map $O(1)$ lookup, `deque` FIFO Queue, `heapq` Max-Heap, `list` LIFO Undo Stack |
| **Member 2** | `src/parser_scraper.py` | Regex extraction (`re`), edge cases, `BeautifulSoup` parsing & offline HTML fallback |
| **Member 3** | `src/matcher.py`, `src/main.py`, `src/app.py` | Weighted set-intersection matching, eligibility thresholds, CLI & Web API integration |
| **Member 4** | `src/analytics.py`, `src/reports.py` | Pandas DataFrame aggregations, NumPy mean/median/std salary stats, CSV & TXT reporting |
