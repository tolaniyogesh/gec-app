// OWNER: Member 3. Talks to POST /correct (see docs/CONTRACT.md).
// Set USE_MOCK = true to develop without the backend.
const USE_MOCK = false;
const API_URL = "/correct";

const MOCK_RESPONSE = {
  results: [
    {
      original: "She go to college every day.", corrected: "She goes to college every day.",
      error_category: "Subject-verb agreement", error_span: "go", explanation: "Use 'goes' instead of 'go'.",
      edits: [{
        category: "Subject-verb agreement", error_span: "go", replacement: "goes",
        start: 4, end: 6, corrected_start: 4, corrected_end: 8,
        explanation: "Use 'goes' instead of 'go'. The verb must agree in number and person with its subject.",
      }],
    },
    {
      original: "The students completed their assignments.", corrected: "The students completed their assignments.",
      error_category: null, error_span: null, explanation: null, edits: [],
    },
  ],
};

const $ = (id) => document.getElementById(id);
let pending = null; // AbortController of the request in progress

// ------------------------------------------------------------------ backend
function isValidResult(r) {
  return r !== null && typeof r === "object" && typeof r.original === "string" &&
    typeof r.corrected === "string" && Array.isArray(r.edits);
}

async function fetchCorrections(text, signal) {
  if (USE_MOCK) return MOCK_RESPONSE.results;

  let res;
  try {
    res = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
      signal,
    });
  } catch (e) {
    if (e.name === "AbortError") throw e;
    throw new Error("Cannot reach the backend. Check that the Flask server is running, then try again.");
  }

  let data;
  try {
    data = await res.json();
  } catch (e) {
    if (e.name === "AbortError") throw e;
    throw new Error(`The server sent an invalid response (status ${res.status}).`);
  }
  if (!res.ok) throw new Error(data?.error || `Server error (status ${res.status}).`);
  if (!Array.isArray(data?.results) || !data.results.every(isValidResult)) {
    throw new Error("The server sent an invalid response.");
  }
  return data.results;
}

// ------------------------------------------------------------------ rendering
// Text is only ever inserted as text nodes, so user input can never run as HTML.
function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children);
  return node;
}

// Wrap the given [start, end] ranges of `text` in <tag>. Offsets count code points, like Python strings.
function highlight(text, ranges, tag) {
  const chars = Array.from(text);
  const nodes = [];
  let pos = 0;
  for (const [start, end] of [...ranges].sort((a, b) => a[0] - b[0])) {
    const from = Math.max(start, pos);
    if (end <= from) continue; // nothing to mark (e.g. a removed word has no place in the corrected text)
    nodes.push(chars.slice(pos, from).join(""), el(tag, "", chars.slice(from, end).join("")));
    pos = end;
  }
  nodes.push(chars.slice(pos).join(""));
  return nodes;
}

function renderEdit(edit) {
  const change = el("p", "change", el("del", "", edit.error_span), " → ",
    edit.replacement ? el("ins", "", edit.replacement) : el("em", "", "remove"));
  return el("li", "", change, el("span", "badge", edit.category), el("p", "why", edit.explanation));
}

function renderResult(r) {
  if (r.corrected === r.original) {
    return el("article", "card ok",
      el("h3", "", "No errors found"), el("p", "sentence", r.original));
  }
  const n = r.edits.length;
  const original = highlight(r.original, r.edits.map((e) => [e.start, e.end]), "del");
  const corrected = highlight(r.corrected, r.edits.map((e) => [e.corrected_start, e.corrected_end]), "ins");
  return el("article", "card err",
    el("h3", "", `${n} ${n === 1 ? "error" : "errors"} found`),
    el("div", "compare",
      el("div", "panel before", el("h4", "", "Original"), el("p", "sentence", ...original)),
      el("div", "panel after", el("h4", "", "Corrected"), el("p", "sentence", ...corrected))),
    el("ul", "edits", ...r.edits.map(renderEdit)));
}

function showResults(results) {
  const wrong = results.filter((r) => r.corrected !== r.original).length;
  const total = `${results.length} ${results.length === 1 ? "sentence" : "sentences"} checked`;
  $("summary").textContent = wrong ? `${total}, ${wrong} corrected.` : `${total}, no errors found.`;
  $("results").replaceChildren(...results.map(renderResult));
  $("output-section").hidden = false;
}

function hideResults() {
  $("results").replaceChildren();
  $("output-section").hidden = true;
}

function setStatus(message, isError = false) {
  $("status").textContent = message;
  $("status").className = isError ? "error" : "";
}

function updateCount() {
  $("char-count").textContent = `${$("text-input").value.length} / ${$("text-input").maxLength}`;
}

// ------------------------------------------------------------------ actions
async function onCheck(event) {
  event.preventDefault(); // submit with fetch() instead of reloading the page
  if (pending) return;
  hideResults();
  const text = $("text-input").value.trim();
  if (!text) {
    setStatus("Enter some text to check.", true);
    $("text-input").focus();
    return;
  }
  const request = pending = new AbortController();
  $("check-btn").disabled = true;
  setStatus("Checking…");
  try {
    const results = await fetchCorrections(text, request.signal);
    if (request.signal.aborted) return;
    showResults(results);
    setStatus("");
  } catch (e) {
    if (!request.signal.aborted) setStatus(e.message, true);
  } finally {
    if (pending === request) {
      pending = null;
      $("check-btn").disabled = false;
    }
  }
}

function onClear() {
  pending?.abort();
  pending = null;
  $("check-btn").disabled = false;
  $("text-input").value = "";
  updateCount();
  hideResults();
  setStatus("");
  $("text-input").focus();
}

$("input-section").addEventListener("submit", onCheck);
$("clear-btn").addEventListener("click", onClear);
$("text-input").addEventListener("input", updateCount);
$("text-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("input-section").requestSubmit();
});
updateCount(); // the browser may restore text after a reload
