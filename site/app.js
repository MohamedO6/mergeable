const $ = id => document.getElementById(id);
const form = $("form");
let report, worker, source;
let active = 0;
function stopWorker() {
  if (worker) worker.terminate();
  worker = undefined;
}
function busy(value) {
  $("run").disabled = value;
  document.querySelectorAll(".example").forEach(btn => btn.disabled = value);
}
function error(message) {
  $("result").textContent = "Could not analyze PR";
  $("status").textContent = message;
  busy(false);
}
function render(data) {
  report = data;
  $("score").textContent = data.score_percent + "%";
  $("result").textContent = data.decision;
  $("status").textContent = "Browser metadata signals · full scoring available in the CLI";
  $("progress").setAttribute("aria-valuenow", data.score_percent);
  $("progress").firstElementChild.style.width = data.score_percent + "%";
  $("checks").replaceChildren();
  for (const check of data.checks) {
    const row = document.createElement("div");
    row.classList.add("check", check.status);
    const name = document.createElement("strong");
    name.textContent = check.status.toUpperCase() + " · " + check.name.replaceAll("_", " ");
    const points = document.createElement("span");
    points.textContent = check.points + "/" + check.max_points;
    const details = document.createElement("p");
    details.textContent = check.detail + (check.fix ? " " + check.fix : "");
    row.append(name, points, details);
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
  const value = $("pr").value.trim();
  const match = value.match(/^https:\/\/github\.com\/([A-Za-z0-9][A-Za-z0-9-]*\/[A-Za-z0-9_.-]+)\/pull\/([1-9][0-9]*)\/?$/);
  if (!match || [".", ".."].includes(match[1].split("/")[1])) {
    error("Paste a public github.com pull request URL.");
    return;
  }
  source = value;
  busy(true);
  $("actions").hidden = true;
  $("score").textContent = "—";
  $("progress").firstElementChild.style.width = "0";
  $("progress").setAttribute("aria-valuenow", "0");
  $("checks").replaceChildren();
  $("notes").replaceChildren();
  $("result").textContent = "Analyzing…";
  $("status").textContent = "Reading GitHub metadata";
  if (!worker) worker = new Worker("worker.js");
  const id = ++active;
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
    error("Could not load the scoring engine. Try again or use the local CLI.");
  };
  worker.postMessage({id, repo: match[1], number: match[2]});
});
document.querySelectorAll(".example").forEach(btn => btn.onclick = () => {
  $("pr").value = btn.dataset.url;
  form.requestSubmit();
});
$("copy").onclick = async () => {
  await navigator.clipboard.writeText(document.querySelector(".terminal code").textContent);
  $("copy").textContent = "Copied";
};
$("share").onclick = async () => {
  const url = new URL(location.href);
  url.searchParams.set("pr", source);
  await navigator.clipboard.writeText(url.href);
  $("share").textContent = "Copied";
};
$("download").onclick = () => {
  let content = "# Mergeable metadata preview\n\n" + source + "\n\n" +
    report.decision + " · " + report.score_percent + "%\n\n";
  content += report.checks.map(c => "- " + c.name + ": " + c.points + "/" + c.max_points + " — " + c.detail).join("\n");
  content += "\n\n" + [...report.blockers, ...report.warnings].join("\n");
  const url = URL.createObjectURL(new Blob([content], {type: "text/markdown"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "mergeable-report.md";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
};
const shared = new URL(location.href).searchParams.get("pr");
if (shared) $("pr").value = shared;
