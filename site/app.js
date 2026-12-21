const $ = id => document.getElementById(id);
const form = $("form");
let report, worker, source, captured;
let active = 0;

function stopWorker() {
  if (worker) worker.terminate();
  worker = undefined;
}

function busy(value) {
  $("run").disabled = value;
  document.querySelectorAll(".example").forEach(btn => btn.disabled = value);
  $("report").setAttribute("aria-busy", String(value));
}

function error(message) {
  $("result").textContent = "Could not analyze PR";
  $("status").textContent = message;
  $("score").textContent = "—";
  $("mode").textContent = "Unavailable";
  $("actions").hidden = true;
  $("progress").firstElementChild.style.width = "0";
  $("progress").setAttribute("aria-valuenow", "0");
  $("checks").replaceChildren();
  $("notes").replaceChildren();
  busy(false);
}

function setSubject(url, label) {
  const subject = $("subject");
  subject.href = url;
  subject.textContent = label;
}

function render(data, snapshotDate = null) {
  report = data;
  captured = snapshotDate;
  const points = data.checks.reduce((total, check) => total + check.points, 0);
  $("score").textContent = points;
  $("result").textContent = data.decision;
  $("mode").textContent = captured ? "Saved example" : "Live preview";
  $("status").textContent = captured
    ? "Captured " + captured + ". Run a live preview to refresh."
    : "Public metadata preview";
  $("progress").setAttribute("aria-valuenow", data.score_percent);
  $("progress").firstElementChild.style.width = data.score_percent + "%";
  $("checks").replaceChildren();
  for (const check of data.checks) {
    const row = document.createElement("div");
    row.classList.add("check", check.status);
    const name = document.createElement("strong");
    name.textContent = check.name.replaceAll("_", " ");
    const state = document.createElement("span");
    state.className = "check-state";
    state.textContent = check.status === "pass" ? "Present" : check.status === "fail" ? "Missing" : "Review";
    const details = document.createElement("p");
    details.textContent = check.detail + (check.fix ? " " + check.fix : "");
    row.append(name, state, details);
    $("checks").append(row);
  }
  $("notes").replaceChildren();
  for (const note of [...data.blockers, ...data.warnings]) {
    const p = document.createElement("p");
    p.textContent = note;
    $("notes").append(p);
  }
  $("actions").hidden = false;
  busy(false);
}

form.addEventListener("submit", event => {
  event.preventDefault();
  if ($("run").disabled) return;
  const value = $("pr").value.trim();
  const match = value.match(/^https:\/\/github\.com\/([A-Za-z0-9][A-Za-z0-9-]*\/[A-Za-z0-9_.-]+)\/pull\/([1-9][0-9]*)\/?$/);
  const id = ++active;
  if (!match || [".", ".."].includes(match[1].split("/")[1])) {
    error("Paste a public github.com pull request URL.");
    return;
  }
  source = value;
  captured = null;
  setSubject(value, match[1] + " #" + match[2]);
  busy(true);
  $("actions").hidden = true;
  $("score").textContent = "—";
  $("mode").textContent = "Checking";
  $("progress").firstElementChild.style.width = "0";
  $("progress").setAttribute("aria-valuenow", "0");
  $("checks").replaceChildren();
  $("notes").replaceChildren();
  $("result").textContent = "Analyzing…";
  $("status").textContent = "Reading GitHub metadata";
  if (!worker) worker = new Worker("worker.js");
  const timer = setTimeout(() => {
    stopWorker();
    error("Analysis timed out. Try again or use the local CLI.");
  }, 90000);
  worker.onmessage = event => {
    if (event.data.id !== id) return;
    if (event.data.status) {
      $("status").textContent = event.data.status;
      return;
    }
    clearTimeout(timer);
    if (event.data.error) { error(event.data.error); return; }
    render(event.data.report);
  };
  worker.onerror = () => {
    clearTimeout(timer);
    stopWorker();
    error("Could not load the preview. Try again or use the local CLI.");
  };
  worker.postMessage({id, repo: match[1], number: match[2]});
});

document.querySelectorAll(".example").forEach(btn => btn.onclick = () => {
  $("pr").value = btn.dataset.url;
  form.requestSubmit();
});

async function copyText(value, button) {
  try {
    await navigator.clipboard.writeText(value);
    const label = button.dataset.originalLabel || button.innerHTML;
    button.dataset.originalLabel = label;
    button.textContent = "Copied";
    setTimeout(() => { button.innerHTML = label; }, 1500);
  } catch {
    window.prompt("Copy this text:", value);
  }
}
$("copy").onclick = () => copyText(document.querySelector(".terminal code").textContent, $("copy"));
$("share").onclick = () => {
  const url = new URL(location.href);
  url.searchParams.set("pr", source);
  copyText(url.href, $("share"));
};
$("download").onclick = () => {
  let content = "# Pullflight metadata preview\n\n" + source + "\n\n" +
    report.decision + " · " + report.score_percent + "%\n\n";
  if (captured) content += "Captured: " + captured + "\n\n";
  content += report.checks.map(c => "- " + c.name + ": " + c.points + "/" + c.max_points + " — " + c.detail).join("\n");
  content += "\n\n" + [...report.blockers, ...report.warnings].join("\n");
  const url = URL.createObjectURL(new Blob([content], {type: "text/markdown"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "pullflight-report.md";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};

const shared = new URL(location.href).searchParams.get("pr");
if (shared) {
  $("pr").value = shared;
} else {
  fetch("example-report.json").then(r => {
    if (!r.ok) throw Error("Missing example");
    return r.json();
  }).then(example => {
    if (active !== 0) return;
    source = example.source;
    setSubject(source, example.label);
    render(example.report, example.captured);
  }).catch(() => { /* The empty state remains usable without the saved report. */ });
}
