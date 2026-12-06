// Group 7 — Recruitment & Employee Skill Analytics System (Frontend Controller)

const state = {
  data: null,
  sampleResumes: [],
};

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => Array.from(document.querySelectorAll(sel));

function notify(message, type = "success", title = "") {
  const stack = $("#toast-stack");
  if (!stack) return;
  const icons = { success: "✓", info: "ℹ", warning: "!", error: "✕" };
  const titles = { success: "Done", info: "Info", warning: "Notice", error: "Error" };

  const item = document.createElement("div");
  item.className = `toast-item ${type}`;
  item.innerHTML = `
    <div class="toast-icon">${icons[type] || "ℹ"}</div>
    <div class="toast-body">
      <strong>${title || titles[type] || "Update"}</strong>
      <span></span>
    </div>
  `;
  item.querySelector("span").textContent = message;
  stack.appendChild(item);

  setTimeout(() => {
    item.classList.add("fade-out");
    setTimeout(() => item.remove(), 260);
  }, 3200);
}

async function api(path, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 7000);
  try {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      signal: controller.signal,
      ...options,
    });
    const json = await res.json();
    if (!res.ok) throw new Error(json.error || "Request failed");
    return json;
  } catch (err) {
    if (err.name === "AbortError") {
      throw new Error("Request timed out. Please verify the server is running.");
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

function safeRun(fn, buttonEl = null) {
  return async (...args) => {
    const prevText = buttonEl ? buttonEl.textContent : "";
    if (buttonEl) {
      buttonEl.disabled = true;
      buttonEl.textContent = "Working...";
    }
    try {
      await fn(...args);
    } catch (err) {
      notify(err.message || "Operation failed", "error");
    } finally {
      if (buttonEl) {
        buttonEl.disabled = false;
        buttonEl.textContent = prevText;
      }
    }
  };
}

function animateNumber(el, target, suffix = "") {
  const numeric = Number(target) || 0;
  const duration = 360;
  const t0 = performance.now();
  function frame(now) {
    const p = Math.min(1, (now - t0) / duration);
    const val = numeric * p;
    el.textContent = Number.isInteger(numeric)
      ? `${Math.round(val)}${suffix}`
      : `${val.toFixed(2)}${suffix}`;
    if (p < 1) requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}

function renderOverview() {
  const { analytics, employers } = state.data;
  const {
    counts,
    offered_salary_stats,
    expected_salary_stats,
    match_score_stats,
    top_skills,
    qualification_distribution,
  } = analytics;

  animateNumber($("#kpi-applicants"), counts.applicants);
  animateNumber($("#kpi-jobs"), counts.jobs);
  $("#kpi-employers-meta").textContent = `${employers.length} Partner Employers`;
  animateNumber($("#kpi-ratio"), counts.applicant_to_job_ratio);
  animateNumber($("#kpi-avg-match"), match_score_stats.mean, "%");

  const maxVal = Math.max(
    1,
    ...top_skills.map((s) => Math.max(s.job_demand, s.applicant_supply))
  );
  $("#skills-chart").innerHTML = top_skills
    .map(
      (s) => `
      <div class="bar-row">
        <div class="bar-meta">
          <strong>${s.skill}</strong>
          <span class="muted">Demand: ${s.job_demand} · Supply: ${s.applicant_supply}</span>
        </div>
        <div class="bar-track"><div class="bar-fill" style="width:${(s.job_demand / maxVal) * 100}%"></div></div>
        <div class="bar-track"><div class="bar-fill supply" style="width:${(s.applicant_supply / maxVal) * 100}%"></div></div>
      </div>`
    )
    .join("");

  const fmt = (n) => Number(n || 0).toLocaleString();
  $("#numpy-stats-grid").innerHTML = `
    <div class="stat-box"><span>Offered Mean</span><strong>${fmt(offered_salary_stats.mean)}</strong></div>
    <div class="stat-box"><span>Offered Median</span><strong>${fmt(offered_salary_stats.median)}</strong></div>
    <div class="stat-box"><span>Offered Std Dev</span><strong>${fmt(offered_salary_stats.std)}</strong></div>
    <div class="stat-box"><span>Expected Mean</span><strong>${fmt(expected_salary_stats.mean)}</strong></div>
    <div class="stat-box"><span>Salary Min</span><strong>${fmt(offered_salary_stats.min)}</strong></div>
    <div class="stat-box"><span>Salary Max</span><strong>${fmt(offered_salary_stats.max)}</strong></div>
  `;

  const totalApp = Math.max(1, counts.applicants);
  $("#qualification-bars").innerHTML = Object.entries(qualification_distribution)
    .map(
      ([deg, count]) => `
      <div class="bar-row">
        <div class="bar-meta"><span>${deg}</span><span>${count}</span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${(count / totalApp) * 100}%"></div></div>
      </div>`
    )
    .join("");
}

function renderApplicants(filter = "") {
  const q = filter.trim().toLowerCase();
  const rows = state.data.applicants.filter((a) => {
    if (!q) return true;
    return (
      a.name.toLowerCase().includes(q) ||
      a.skills.some((s) => s.toLowerCase().includes(q))
    );
  });

  $("#applicants-tbody").innerHTML = rows
    .map(
      (a) => `
      <tr>
        <td><strong>${a.applicant_id}</strong></td>
        <td>${a.name}</td>
        <td>${a.email}<br><span class="muted">${a.phone}</span></td>
        <td>${a.education}</td>
        <td>${a.experience_years}y</td>
        <td>${Number(a.expected_salary).toLocaleString()}</td>
        <td>${a.skills.map((s) => `<span class="pill">${s}</span>`).join("")}</td>
        <td><button class="btn btn-xs edit-app-btn" data-id="${a.applicant_id}">Edit</button></td>
      </tr>`
    )
    .join("");

  $$(".edit-app-btn").forEach((btn) => {
    btn.onclick = () => {
      const app = state.data.applicants.find((x) => x.applicant_id === btn.dataset.id);
      if (!app) return;
      $("#app-edit-id").value = app.applicant_id;
      $("#applicant-form-title").textContent = `Edit ${app.applicant_id} (${app.name})`;
      $("#app-name").value = app.name;
      $("#app-email").value = app.email;
      $("#app-phone").value = app.phone;
      $("#app-education").value = app.education;
      $("#app-exp").value = app.experience_years;
      $("#app-salary").value = app.expected_salary;
      $("#app-skills").value = app.skills.join(", ");
      $("#btn-cancel-edit").classList.remove("hidden");
    };
  });
}

function renderJobsAndEmployers(filter = "") {
  const { jobs, employers } = state.data;
  $("#count-jobs-badge").textContent = jobs.length;
  $("#count-emp-badge").textContent = employers.length;

  const empSel = $("#job-employer-select");
  const prevEmp = empSel.value;
  empSel.innerHTML = employers
    .map((e) => `<option value="${e.employer_id}">${e.company_name} (${e.employer_id})</option>`)
    .join("");
  if (prevEmp && employers.some((e) => e.employer_id === prevEmp)) empSel.value = prevEmp;

  const q = filter.trim().toLowerCase();
  const visibleJobs = jobs.filter((j) => {
    if (!q) return true;
    return (
      j.title.toLowerCase().includes(q) ||
      j.company_name.toLowerCase().includes(q) ||
      j.required_skills.some((s) => s.toLowerCase().includes(q))
    );
  });

  $("#jobs-grid").innerHTML = visibleJobs
    .map(
      (j) => `
      <article class="job-item">
        <div class="card-head">
          <strong>${j.title}</strong>
          <span class="tag">${j.job_id}</span>
        </div>
        <p class="muted">${j.company_name} · ${j.location} · <em>${j.source}</em></p>
        <p class="muted">${j.min_education}+ · ${j.min_experience}+ yrs · Salary: ${Number(j.salary_min).toLocaleString()} – ${Number(j.salary_max).toLocaleString()}</p>
        <p class="job-desc">${j.description || "No description provided."}</p>
        <div>${j.required_skills.map((s) => `<span class="pill">${s}</span>`).join("")}</div>
      </article>`
    )
    .join("");

  $("#employers-tbody").innerHTML = employers
    .map(
      (e) => `
      <tr>
        <td><strong>${e.employer_id}</strong></td>
        <td>${e.company_name}</td>
        <td>${e.industry}</td>
        <td>${e.location}</td>
        <td>${e.contact_email || "—"}</td>
        <td><button class="btn btn-xs edit-emp-btn" data-id="${e.employer_id}">Edit</button></td>
      </tr>`
    )
    .join("");

  $$(".edit-emp-btn").forEach((btn) => {
    btn.onclick = () => {
      const emp = employers.find((x) => x.employer_id === btn.dataset.id);
      if (!emp) return;
      $("#emp-edit-id").value = emp.employer_id;
      $("#emp-form-title").textContent = `Edit ${emp.employer_id}`;
      $("#emp-name").value = emp.company_name;
      $("#emp-industry").value = emp.industry;
      $("#emp-location").value = emp.location;
      $("#emp-email").value = emp.contact_email || "";
      $("#btn-cancel-emp-edit").classList.remove("hidden");
    };
  });

  const select = $("#match-job-select");
  const prev = select.value;
  select.innerHTML = jobs
    .map((j) => `<option value="${j.job_id}">${j.job_id} — ${j.title} (${j.company_name})</option>`)
    .join("");
  if (prev && jobs.some((j) => j.job_id === prev)) select.value = prev;
}

async function runMatch() {
  const jobId = $("#match-job-select").value;
  if (!jobId) return;
  const eligibleOnly = $("#match-eligible-only").checked;
  const res = await api(`/api/match/job/${jobId}?eligible_only=${eligibleOnly}`);
  const list = res.ranked_candidates;

  $("#match-results").innerHTML = list.length
    ? list
        .map(
          (c, idx) => `
          <div class="match-item">
            <div class="match-head">
              <div>
                <strong>#${idx + 1} ${c.applicant_name}</strong>
                <span class="muted">(${c.applicant_id} · ${c.education} · ${c.experience_years}y)</span>
              </div>
              <div style="display:flex;align-items:center;gap:8px;">
                <span class="pill ${c.eligible ? "ok" : "miss"}">${c.eligible ? "Eligible" : "Below Threshold"}</span>
                <span class="score-badge">${c.score}%</span>
                <button class="btn btn-xs apply-btn" data-app="${c.applicant_id}" data-job="${c.job_id}">Apply</button>
              </div>
            </div>
            <div class="bar-track" style="margin:8px 0;"><div class="bar-fill" style="width:${c.score}%"></div></div>
            <div>
              ${c.matched_skills.map((s) => `<span class="pill ok">✓ ${s}</span>`).join("")}
              ${c.missing_skills.map((s) => `<span class="pill miss">✕ ${s}</span>`).join("")}
            </div>
          </div>`
        )
        .join("")
    : `<p class="muted">No candidates matched the active filter.</p>`;

  $$(".apply-btn").forEach((btn) => {
    btn.onclick = safeRun(async () => {
      const out = await api("/api/applications", {
        method: "POST",
        body: JSON.stringify({ applicant_id: btn.dataset.app, job_id: btn.dataset.job }),
      });
      state.data = out.state;
      renderAll();
      notify(`Application ${out.application.application_id} added to FIFO Screening Queue.`, "success", "Application Submitted");
    }, btn);
  });
}

function renderPipeline() {
  const { screening_queue, undo_history, applications, valid_statuses } = state.data;
  $("#undo-count").textContent = undo_history.length;

  $("#queue-list").innerHTML = screening_queue.length
    ? screening_queue
        .map(
          (q, i) => `
          <div class="stack-item">
            <span><strong>${i === 0 ? "NEXT → " : ""}${q.application_id}</strong> · ${q.applicant_name} → ${q.job_title}</span>
            <span class="score-badge">${q.match_score}%</span>
          </div>`
        )
        .join("")
    : `<p class="muted">FIFO Screening Queue is empty.</p>`;

  $("#undo-list").innerHTML = undo_history.length
    ? undo_history
        .map(
          (u, i) => `
          <div class="stack-item">
            <span><strong>${i === 0 ? "TOP → " : ""}${u.action_type}</strong>: ${u.description}</span>
            <span class="muted">${u.timestamp}</span>
          </div>`
        )
        .join("")
    : `<p class="muted">Undo Stack is empty.</p>`;

  $("#applications-tbody").innerHTML = applications
    .map(
      (ap) => `
      <tr>
        <td><strong>${ap.application_id}</strong></td>
        <td>${ap.applicant_name}</td>
        <td>${ap.job_title}</td>
        <td><strong>${ap.match_score}%</strong></td>
        <td>
          <select class="status-select" data-id="${ap.application_id}">
            ${valid_statuses
              .map((st) => `<option value="${st}" ${st === ap.status ? "selected" : ""}>${st}</option>`)
              .join("")}
          </select>
        </td>
      </tr>`
    )
    .join("");

  $$(".status-select").forEach((sel) => {
    sel.onchange = safeRun(async () => {
      const out = await api(`/api/applications/${sel.dataset.id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status: sel.value }),
      });
      state.data = out.state;
      renderAll();
      notify(`${sel.dataset.id} moved to ${sel.value} (saved in Undo Stack).`, "success", "Status Updated");
    });
  });
}

function renderAll() {
  renderOverview();
  renderApplicants($("#applicant-search").value);
  renderJobsAndEmployers($("#job-search").value);
  renderPipeline();
}

async function init() {
  $$(".tab-btn").forEach((btn) => {
    btn.onclick = () => {
      $$(".tab-btn").forEach((b) => b.classList.remove("active"));
      $$(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      $(`#tab-${btn.dataset.tab}`).classList.add("active");
    };
  });

  $$(".subtab-btn").forEach((btn) => {
    btn.onclick = () => {
      $$(".subtab-btn").forEach((b) => b.classList.remove("active"));
      $$(".subpanel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      $(`#subtab-${btn.dataset.subtab}`).classList.add("active");
    };
  });

  try {
    state.data = await api("/api/state");
    const badge = $("#engine-badge");
    badge.textContent = "● Python Engine Live";
    badge.classList.remove("offline");

    const sampleRes = await api("/api/sample-resumes");
    state.sampleResumes = sampleRes.samples || [];

    renderAll();
    await runMatch();

    const params = new URLSearchParams(window.location.search);
    const reqTab = params.get("tab");
    if (reqTab) {
      const tabBtn = $(`.tab-btn[data-tab="${reqTab}"]`);
      if (tabBtn) tabBtn.click();
    }
    const reqSub = params.get("subtab");
    if (reqSub) {
      const subBtn = $(`.subtab-btn[data-subtab="${reqSub}"]`);
      if (subBtn) subBtn.click();
    }
  } catch (err) {
    const badge = $("#engine-badge");
    badge.textContent = "Backend Offline — Run python src/app.py";
    badge.classList.add("offline");
    notify("Run `python src/app.py` to activate the live Python backend.", "warning", "Server Offline");
  }

  $$(".sample-resume-btn").forEach((btn) => {
    btn.onclick = () => {
      const item = state.sampleResumes[Number(btn.dataset.index)];
      if (item) {
        $("#resume-input").value = item.content;
        notify(`Loaded ${item.filename} into parser.`, "info", "Sample Loaded");
      }
    };
  });

  $("#btn-parse-resume").onclick = safeRun(async () => {
    const text = $("#resume-input").value;
    if (!text.trim()) return notify("Paste resume text first.", "warning", "Empty Input");
    const { parsed } = await api("/api/parse-resume", {
      method: "POST",
      body: JSON.stringify({ text }),
    });
    $("#app-name").value = parsed.name || "";
    $("#app-email").value = parsed.email || "";
    $("#app-phone").value = parsed.phone || "";
    $("#app-education").value = parsed.education || "Bachelor";
    $("#app-exp").value = parsed.experience_years ?? 0;
    $("#app-skills").value = (parsed.skills || []).join(", ");
    notify("Email, phone, experience, education & skills extracted.", "success", "Regex Extraction Complete");
  }, $("#btn-parse-resume"));

  $("#applicant-form").onsubmit = safeRun(async (e) => {
    e.preventDefault();
    const editId = $("#app-edit-id").value;
    const payload = {
      name: $("#app-name").value,
      email: $("#app-email").value,
      phone: $("#app-phone").value,
      education: $("#app-education").value,
      experience_years: Number($("#app-exp").value),
      expected_salary: Number($("#app-salary").value),
      skills: $("#app-skills").value,
    };
    const out = editId
      ? await api(`/api/applicants/${editId}`, { method: "PUT", body: JSON.stringify(payload) })
      : await api("/api/applicants", { method: "POST", body: JSON.stringify(payload) });
    state.data = out.state;
    $("#applicant-form").reset();
    $("#app-edit-id").value = "";
    $("#applicant-form-title").textContent = "Register / Edit Applicant";
    $("#btn-cancel-edit").classList.add("hidden");
    renderAll();
    await runMatch();
    notify(
      editId ? `Updated ${editId} (saved to Undo Stack).` : `Registered ${out.applicant.name} (${out.applicant.applicant_id}).`,
      "success",
      editId ? "Applicant Updated" : "Applicant Registered"
    );
  });

  $("#btn-cancel-edit").onclick = () => {
    $("#applicant-form").reset();
    $("#app-edit-id").value = "";
    $("#applicant-form-title").textContent = "Register / Edit Applicant";
    $("#btn-cancel-edit").classList.add("hidden");
  };

  $("#applicant-search").oninput = (e) => renderApplicants(e.target.value);
  $("#job-search").oninput = (e) => renderJobsAndEmployers(e.target.value);

  $("#job-form").onsubmit = safeRun(async (e) => {
    e.preventDefault();
    const empId = $("#job-employer-select").value;
    const emp = state.data.employers.find((x) => x.employer_id === empId);
    const out = await api("/api/jobs", {
      method: "POST",
      body: JSON.stringify({
        title: $("#job-title").value,
        employer_id: empId,
        company_name: emp ? emp.company_name : "Partner Corp",
        min_education: $("#job-edu").value,
        min_experience: Number($("#job-exp").value),
        salary_min: Number($("#job-sal-min").value),
        salary_max: Number($("#job-sal-max").value),
        location: $("#job-location").value,
        required_skills: $("#job-skills").value,
        description: $("#job-desc").value,
      }),
    });
    state.data = out.state;
    $("#job-form").reset();
    renderAll();
    await runMatch();
    notify(`Posted ${out.job.title} (${out.job.job_id}).`, "success", "Vacancy Published");
  });

  $("#employer-form").onsubmit = safeRun(async (e) => {
    e.preventDefault();
    const editId = $("#emp-edit-id").value;
    const payload = {
      company_name: $("#emp-name").value,
      industry: $("#emp-industry").value,
      location: $("#emp-location").value,
      contact_email: $("#emp-email").value,
    };
    const out = editId
      ? await api(`/api/employers/${editId}`, { method: "PUT", body: JSON.stringify(payload) })
      : await api("/api/employers", { method: "POST", body: JSON.stringify(payload) });
    state.data = out.state;
    $("#employer-form").reset();
    $("#emp-edit-id").value = "";
    $("#emp-form-title").textContent = "Register / Edit Employer";
    $("#btn-cancel-emp-edit").classList.add("hidden");
    renderAll();
    notify(
      editId ? `Updated ${out.employer.company_name}.` : `Added ${out.employer.company_name} (${out.employer.employer_id}).`,
      "success",
      editId ? "Employer Updated" : "Employer Registered"
    );
  });

  $("#btn-cancel-emp-edit").onclick = () => {
    $("#employer-form").reset();
    $("#emp-edit-id").value = "";
    $("#emp-form-title").textContent = "Register / Edit Employer";
    $("#btn-cancel-emp-edit").classList.add("hidden");
  };

  $("#btn-scrape-jobs").onclick = safeRun(async () => {
    const raw = $("#scrape-urls").value.trim();
    const out = await api("/api/scrape-jobs", {
      method: "POST",
      body: JSON.stringify({ urls: raw || null }),
    });
    state.data = out.state;
    renderAll();
    await runMatch();
    const banner = $("#scrape-status");
    banner.classList.remove("hidden");
    banner.textContent = `Scraped ${out.found} jobs (${out.newly_imported} newly imported) across: ${out.source}.${out.warning ? " " + out.warning : ""}`;
    notify(`Imported ${out.found} jobs from ${out.sources.length} portal(s).`, "success", "Multi-Portal Scrape Done");
  }, $("#btn-scrape-jobs"));

  $("#btn-run-match").onclick = safeRun(runMatch, $("#btn-run-match"));
  $("#match-job-select").onchange = safeRun(runMatch);
  $("#match-eligible-only").onchange = safeRun(runMatch);

  $("#btn-screen-next").onclick = safeRun(async () => {
    const status = $("#screen-target-status").value;
    const out = await api("/api/queue/screen-next", {
      method: "POST",
      body: JSON.stringify({ status }),
    });
    state.data = out.state;
    renderAll();
    if (out.processed) {
      notify(`${out.processed.application_id} (${out.processed.applicant_name}) → ${status}.`, "success", "FIFO Screened");
    } else {
      notify(out.message, "info", "Queue Empty");
    }
  }, $("#btn-screen-next"));

  const triggerUndo = safeRun(async () => {
    const out = await api("/api/undo", { method: "POST" });
    state.data = out.state;
    renderAll();
    await runMatch();
    if (out.undone) {
      notify(out.undone.description, "info", "Action Undone");
    } else {
      notify(out.message, "info", "Undo Stack Empty");
    }
  });
  $("#btn-undo-top").onclick = triggerUndo;
  $("#btn-undo-panel").onclick = triggerUndo;

  $("#btn-generate-reports").onclick = safeRun(async () => {
    const out = await api("/api/reports/generate", { method: "POST" });
    $("#report-preview").innerHTML = `
      <div class="info-banner">
        Exported <strong>${out.applicant_rows.length}</strong> applicant rows &amp; <strong>${out.job_rows.length}</strong> job rows to <code>reports/</code> (CSV + TXT).
      </div>`;
    notify("Applicant-wise and job-wise CSV & TXT reports exported.", "success", "Reports Ready");
  }, $("#btn-generate-reports"));
}

init();
