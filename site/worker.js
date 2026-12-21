// Public, token-free metadata preview. All PR content remains data.
async function getJSON(url) {
  const response = await fetch(url, {credentials: "omit", signal: AbortSignal.timeout(20000)});
  if (!response.ok) throw Error(response.status === 403 || response.status === 429 ?
    "GitHub's public request limit was reached. Try again later." : "GitHub returned HTTP " + response.status);
  const text = await response.text();
  if (text.length > 8_000_000) throw Error("Response too large for browser preview");
  return JSON.parse(text);
}

function testPath(path) {
  return !/\.(md|rst|txt|json|csv|ya?ml|toml)$/i.test(path) &&
    /(^|\/)(tests?|__tests__|specs?|e2e|cypress)\/|(^|\/)test_[^/]+\.py$|_test\.\w+$|\.(test|spec)\.\w+$|Tests?\.(java|cs|kt|swift)$/i.test(path);
}

function summarize(pr, files) {
  const checks = [];
  function check(name, pass, detail, fix) {
    checks.push({name, status: pass ? "pass" : "warn", points: Number(pass), max_points: 1, detail, fix: pass ? "" : fix});
  }
  const body = (pr.body || "").replace(/<!--[\s\S]*?(?:-->|$)/g, "");
  const lines = pr.additions + pr.deletions;
  const tests = files.filter(f => testPath(f.filename) && ["added", "modified"].includes(f.status) && f.additions > 0);
  const docs = files.length > 0 && files.every(f => /\.(md|mdx|rst|adoc|txt)$/i.test(f.filename));
  check("focused scope", files.length > 0 && files.length <= 10, files.length + " changed files.", "Review whether the PR can be split.");
  check("small diff", lines > 0 && lines <= 100, lines + " added and deleted lines.", "Check whether the change can be reviewed in smaller units.");
  check("test file changes", docs || tests.length > 0,
    docs ? "Documentation-only paths." : tests.length + (tests.length === 1 ? " test file" : " test files") + " with added lines. Assertions were not verified.",
    "Review the test evidence for this change.");
  const words = body.trim().split(/\s+/).filter(Boolean);
  check("description length", words.length >= 20 && new Set(words.map(w => w.toLowerCase())).size >= 8,
    words.length + " visible words in the PR body.", "Explain the change and its impact.");
  check("disclosure wording", /\b(ai[- ]assisted|ai[- ]generated|no ai was used|used (?:ai|copilot|chatgpt|codex)|written without ai)\b/i.test(body),
    "Checked for explicit AI-use wording.", "Follow the project's disclosure policy.");
  const count = checks.reduce((n, c) => n + c.points, 0);
  const warnings = ["Browser metadata preview only. For assertion-level checks, repository configuration and full scoring, use the Pullflight CLI."];
  const deleted = files.filter(f => f.status === "removed" && testPath(f.filename));
  if (deleted.length) warnings.push("Deleted test files: " + deleted.map(f => f.filename).join(", "));
  return {decision: count + " of " + checks.length + " signals present", score_percent: Math.round(count / checks.length * 100),
          checks, blockers: [], warnings};
}
self.onmessage = async ({data: {id, repo, number}}) => {
  try {
    const url = "https://api.github.com/repos/" + repo + "/pulls/" + number;
    const pr = await getJSON(url);
    if (pr.changed_files > 100) throw Error("More than 100 changed files. Use the CLI.");
    const files = await getJSON(url + "/files?per_page=100");
    if (!Array.isArray(files) || files.length !== pr.changed_files) throw Error("Incomplete file list. Try again.");
    postMessage({id, report: summarize(pr, files)});
  } catch (err) { postMessage({id, error: String(err.message || err)}); }
};
