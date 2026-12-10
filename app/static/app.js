/** Browser interactions for the DevInsight AI workspace. */

const $ = (id) => document.getElementById(id);

document.querySelectorAll(".nav-item").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".nav-item").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
    document.querySelectorAll(".tab-panel").forEach((panel) => panel.classList.add("hidden"));
    $(`tab-${button.dataset.tab}`).classList.remove("hidden");
    if (button.dataset.tab === "repository") loadProjects();
    if (button.dataset.tab === "history") loadHistory();
  });
});

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  })[char]);
}

function renderReport(report) {
  const findings = report.findings || [];
  const findingHtml = findings.length ? findings.map((item) => `
    <article class="finding">
      <div class="finding-head"><strong>${escapeHtml(item.title || "Finding")}</strong>
      <span class="severity ${escapeHtml((item.severity || "info").toLowerCase())}">${escapeHtml(item.severity || "info")}</span></div>
      <p>${escapeHtml(item.explanation || "")}</p>
      <p><b>Recommendation:</b> ${escapeHtml(item.recommendation || "Review manually.")}</p>
      ${item.line ? `<small class="muted">Line ${escapeHtml(item.line)}</small>` : ""}
    </article>`).join("") : '<p class="muted">No additional findings were returned. Review the summary and static analysis below.</p>';
  const tests = (report.tests || []).map((test) => `<li>${escapeHtml(test)}</li>`).join("");
  const refs = (report.references || []).map((ref) => `<li>${escapeHtml(ref.file_path)} · ${escapeHtml(ref.symbol)}</li>`).join("");
  $("result").innerHTML = `
    <div class="card"><h3>Investigation report <span class="pill">#${escapeHtml(report.analysis_id)}</span></h3>
      <p>${escapeHtml(report.summary || "Analysis completed.")}</p>
      <h3>Findings (${findings.length})</h3>${findingHtml}
      ${report.suggested_code ? `<h3>Suggested code (review before use)</h3><pre class="code-output">${escapeHtml(report.suggested_code)}</pre>` : ""}
      ${tests ? `<h3>Suggested tests</h3><ul>${tests}</ul>` : ""}
      ${refs ? `<h3>Repository references</h3><ul>${refs}</ul>` : ""}
      ${report.limitations?.length ? `<h3>Limitations</h3><ul>${report.limitations.map(x => `<li>${escapeHtml(x)}</li>`).join("")}</ul>` : ""}
    </div>`;
  $("result").classList.remove("hidden");
}

$("analyzeBtn").addEventListener("click", async () => {
  const code = $("code").value;
  if (!code.trim()) return alert("Paste Python code first.");
  const button = $("analyzeBtn");
  button.disabled = true; button.textContent = "Analyzing…";
  try {
    const response = await fetch("/api/analyze", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({code, filename: $("filename").value, focus: $("focus").value})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Analysis request failed.");
    renderReport(data);
  } catch (error) { alert(error.message); }
  finally { button.disabled = false; button.textContent = "✦ Analyze code"; }
});

$("uploadBtn").addEventListener("click", async () => {
  const file = $("zipFile").files[0];
  if (!file) return alert("Choose a ZIP file first.");
  const form = new FormData();
  form.append("file", file); form.append("name", $("projectName").value || file.name);
  $("uploadBtn").disabled = true; $("uploadStatus").textContent = "Uploading and indexing…";
  try {
    const response = await fetch("/api/projects/upload", {method: "POST", body: form});
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Upload failed.");
    $("uploadStatus").textContent = `Indexed project #${data.project_id}: ${data.name}`;
    loadProjects();
  } catch (error) { $("uploadStatus").textContent = error.message; }
  finally { $("uploadBtn").disabled = false; }
});

async function loadProjects() {
  const response = await fetch("/api/projects");
  const projects = await response.json();
  $("projectsList").innerHTML = projects.length ? projects.map(p =>
    `<div class="project-row"><b>${escapeHtml(p.name)}</b> · ${p.chunk_count} code chunks <button data-project="${p.id}" class="api-link">Use for context</button></div>`
  ).join("") : "No projects indexed yet.";
  $("projectsList").querySelectorAll("button").forEach(btn => btn.addEventListener("click", () => {
    const projectId = btn.dataset.project;
    const code = $("code").value;
    if (!code.trim()) { alert("Paste code in Code analysis first, then use the API endpoint /api/projects/" + projectId + "/analyze with your source."); return; }
    alert("Project selected: #" + projectId + ". For contextual analysis, send POST /api/projects/" + projectId + "/analyze from the API docs.");
  }));
}

async function loadHistory() {
  const response = await fetch("/api/analyses");
  const rows = await response.json();
  $("historyList").innerHTML = rows.length ? rows.map(row =>
    `<div class="history-row"><b>#${row.id} ${escapeHtml(row.source_name)}</b><span class="muted"> · ${escapeHtml(new Date(row.created_at).toLocaleString())}</span></div>`
  ).join("") : "No analyses yet.";
}
