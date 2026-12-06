# Project Report — Group 7: Recruitment and Employee Skill Analytics System

## 1. Problem Definition & Objectives
A recruitment agency manages high volumes of applicant resumes, employer vacancies, skill requirements, and incoming applications. Manual screening is slow, error-prone, and fails to surface workforce skill gaps or salary trends.

**Objectives:**
1. Maintain structured `Applicant`, `Employer`, `JobVacancy`, and `Application` records using OOP principles.
2. Parse emails, phone numbers, years of experience, education, and skills from unstructured resumes using Regular Expressions (`re`).
3. Scrape job postings from permitted portals using `requests` and `BeautifulSoup`, with a local HTML snapshot fallback for reliability.
4. Match candidates to vacancies using set intersection (`required_skills.intersection(applicant_skills)`) combined with minimum experience and education filters, ranking candidates via a max-heap priority queue.
5. Analyze skill demand vs. supply, salary statistics (mean, median, min, max, standard deviation), applicant-to-job ratios, and qualification distributions using **Pandas** and **NumPy**.
6. Export applicant-wise and job-wise reports in **CSV** and formatted **TXT** formats.

---

## 2. System Architecture & Algorithms

```mermaid
flowchart LR
    UI["Web Dashboard (web/) & CLI (main.py)"] --> SYS["RecruitmentSystem Facade (system.py)"]
    SYS --> DS["Models & Data Structures (models.py, data_structures.py)"]
    SYS --> PS["Regex Parser & Scraper (parser_scraper.py)"]
    SYS --> MAT["Matching Engine (matcher.py)"]
    SYS --> ANA["Pandas & NumPy Analytics (analytics.py)"]
    SYS --> REP["CSV & TXT Reports (reports.py)"]
```

### Weighted Candidate Matching Algorithm (`src/matcher.py`)
For an applicant $A$ and job $J$:
- **Skill Score (70 pts):** $\frac{|R_J \cap S_A|}{|R_J|} \times 70$ using Python `set.intersection()`.
- **Experience Score (20 pts):** $20$ if $\text{exp}_A \ge \text{min\_exp}_J$, otherwise proportional $(\text{exp}_A / \text{min\_exp}_J) \times 20$.
- **Education Score (10 pts):** $10$ if $\text{rank}(\text{edu}_A) \ge \text{rank}(\text{edu}_J)$, otherwise scaled down.
- **Eligibility Flag:** `True` iff experience threshold met, education threshold met, and $|R_J \cap S_A| > 0$.

---

## 3. Data Structures Used & Complexity Analysis

| Structure | Implementation | Role in System | Time Complexity | Space |
| --- | --- | --- | --- | --- |
| **Hash Map** | `HashRegistry` (`dict`) | Maps `applicant_id`, `job_id`, `employer_id`, `application_id` to objects | $O(1)$ avg get/put/del | $O(n)$ |
| **Set** | `Applicant.skills`, `JobVacancy.required_skills` | Deduplicated skill storage and fast intersection | $O(1)$ lookup, $O(\min(|A|,|B|))$ intersection | $O(s)$ |
| **FIFO Queue** | `ScreeningQueue` (`collections.deque`) | Processes incoming applications in submission order | $O(1)$ `append` / `popleft` | $O(n)$ |
| **Priority Queue** | `CandidatePriorityQueue` (`heapq` with negated score) | Dequeues highest-scoring candidate first | $O(\log n)$ `heappush` / `heappop` | $O(n)$ |
| **LIFO Stack** | `ActionHistoryStack` (Python `list`) | Undoes recent applicant edits, status changes, and dequeues | $O(1)$ `append` / `pop` | $O(k)$ |

---

## 4. Implementation Highlights
- **Regex Patterns (`src/parser_scraper.py`):**
  - Email: `r'[\w\.-]+@[\w\.-]+\.\w+'`
  - Phone: `r'\+?\d[\d\s-]{8,13}\d'`
  - Experience: `r'(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)'`
- **BeautifulSoup Scraper (`src/parser_scraper.py`):** Targets `.job-card` blocks via CSS selectors and falls back to `data/mock_job_portal.html` if offline.
- **Pandas & NumPy (`src/analytics.py`):** Converts entities into DataFrames; computes `np.mean`, `np.median`, `np.min`, `np.max`, and `np.std` on offered/expected salaries and `pd.Series.value_counts()` for skill demand and education distributions.

---

## 5. Sample Outputs & Verification
- Verified all unit and API tests via `python -m unittest -v tests/test_system.py` (`tests/test_system.py`).
- Generated `reports/applicant_report.csv`, `reports/applicant_report.txt`, `reports/job_report.csv`, and `reports/job_report.txt`.
