// OWNER: Member 3. Talks to POST /correct (see docs/CONTRACT.md).
// Set USE_MOCK = true to develop without the backend.
const USE_MOCK = false;
const API_URL = "/correct";

const $ = (id) => document.getElementById(id);
const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

function setStatus(msg, isError = false) {
  $("status").textContent = msg;
  $("status").className = isError ? "error" : "";
}

async function fetchCorrections(text) {
  if (USE_MOCK) {
    return { results: [{ original: text, corrected: text, error_category: null, error_span: null, explanation: null }] };
  }
  const res = await fetch(API_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  let data;
  try { data = await res.json(); } catch { throw new Error("Invalid response from server."); }
  if (!res.ok) throw new Error(data.error || `Server error (${res.status}).`);
  if (!Array.isArray(data.results)) throw new Error("Malformed response from server.");
  return data;
}

// TODO(Member 3): highlight the exact wrong/fixed words (diff) instead of whole-sentence marks.
function renderResult(r) {
  const hasError = r.corrected !== r.original;
  const orig = hasError && r.error_span ? esc(r.original).replace(esc(r.error_span), `<span class="wrong">${esc(r.error_span)}</span>`) : esc(r.original);
  return `
    <div class="card ${hasError ? "err" : "ok"}">
      <div class="row"><span class="label">Original:</span>${orig}</div>
      <div class="row"><span class="label">Corrected:</span>${hasError ? `<span class="fixed">${esc(r.corrected)}</span>` : esc(r.corrected) + " ✓"}</div>
      ${hasError ? `<div class="row"><span class="label">Category:</span><span class="badge">${esc(r.error_category || "Other")}</span></div>
      <div class="row"><span class="label">Explanation:</span>${esc(r.explanation || "")}</div>` : ""}
    </div>`;
}

async function onCheck() {
  const text = $("text-input").value.trim();
  if (!text) { setStatus("Please enter some text first.", true); return; }
  $("check-btn").disabled = true;
  setStatus("Checking...");
  try {
    const data = await fetchCorrections(text);
    $("results").innerHTML = data.results.map(renderResult).join("");
    $("output-section").hidden = false;
    setStatus("");
  } catch (e) {
    const offline = e instanceof TypeError;
    setStatus(offline ? "Cannot reach the backend. Is the Flask server running?" : e.message, true);
  } finally {
    $("check-btn").disabled = false;
  }
}

function onClear() {
  $("text-input").value = "";
  $("results").innerHTML = "";
  $("output-section").hidden = true;
  setStatus("");
}

$("check-btn").addEventListener("click", onCheck);
$("clear-btn").addEventListener("click", onClear);
