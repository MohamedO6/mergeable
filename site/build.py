"""Build the public static playground without credentials or runtime dependencies."""
import argparse
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def build(destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "style.css", "app.js", "worker.js",
                 "example-report.json", "space-grotesk.woff2", "font-license.txt"):
        shutil.copy2(ROOT / "site" / name, destination / name)
    for name in ("logo-dark.svg", "logo-light.svg", "favicon.ico"):
        shutil.copy2(ROOT / "assets" / "brand" / name, destination / name)
    (destination / ".nojekyll").touch()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination")
    build(parser.parse_args().destination)
