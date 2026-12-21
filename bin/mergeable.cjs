#!/usr/bin/env node
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const entry = path.resolve(__dirname, "..", "mergeable.py");
const candidates = process.platform === "win32" ? ["python", "py"] : ["python3", "python"];
for (const python of candidates) {
  const probe = spawnSync(python, ["-c", "import tomllib"], { stdio: "ignore" });
  if (probe.status !== 0) continue;
  const result = spawnSync(python, [entry, ...process.argv.slice(2)], { stdio: "inherit" });
  process.exit(result.status ?? 2);
}
console.error("Install Python 3.11+ and put it on PATH to use Mergeable.");
process.exit(2);
