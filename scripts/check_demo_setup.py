"""Check local demo prerequisites without contacting providers or displaying secrets.

python scripts/check_demo_setup.py          # missing optional chat setup is a warning
python scripts/check_demo_setup.py --live   # also require local v4 prerequisites
"""
import sys

sys.dont_write_bytecode = True

import argparse
import os
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/corpus/raw"
KEYS = ("VOYAGE_API_KEY", "PINECONE_API_KEY", "OPENROUTER_API_KEY")


def dependencies(packages):
    missing = []
    for name, minimum in packages.items():
        try:
            installed = version(name)
            if minimum:
                from packaging.version import Version
                if Version(installed) < Version(minimum):
                    missing.append(f"{name}>={minimum}")
        except (PackageNotFoundError, ImportError, ValueError):
            missing.append(name)
    return missing


def check_keys():
    env = ROOT / ".env"
    values = {key: os.getenv(key, "") for key in KEYS}
    if env.is_file():
        try:
            from dotenv import dotenv_values
            # lab.setup gives .env precedence, including explicitly empty values.
            values.update({k: v for k, v in dotenv_values(env).items() if k in KEYS and v is not None})
        except (ImportError, OSError, UnicodeError):
            return "Could not check .env. Check encoding, permissions and python-dotenv."
    missing = [key for key in KEYS if not values[key].strip()]
    return "Missing in .env or environment: " + ", ".join(missing) if missing else ""


def main():
    parser = argparse.ArgumentParser(description="Inspect the local demo setup with no API calls.")
    parser.add_argument("--live", action="store_true", help="require chat prerequisites as well")
    args = parser.parse_args()
    dashboard, chat = [], []
    if sys.version_info < (3, 10):
        dashboard.append("Use Python 3.10 or newer. The project was tested with 3.12.")
    missing = dependencies({"streamlit": "1.68", "pandas": "2.2", "plotly": "6.0"})
    if missing:
        dashboard.append(f"Install app/requirements.txt in this environment. Check {', '.join(missing)}.")
    try:
        sys.path.insert(0, str(ROOT / "app"))
        from household import load_demo
        load_demo()
        if not (ROOT / "app/client/index.html").is_file():
            dashboard.append("Missing app/client/index.html. Check the branch checkout.")
    except (ImportError, OSError, ValueError, KeyError):
        dashboard.append("Check the demo files with python tests/validate_four_cards.py.")

    missing = dependencies({"voyageai": "0.6.1", "pinecone": "", "langchain-openai": "",
                            "python-dotenv": "", "numpy": "", "pyyaml": "", "rank-bm25": "", "pymupdf": ""})
    if missing:
        chat.append(f"Install notebooks/requirements.txt in this environment. Check {', '.join(missing)}.")
    if issue := check_keys():
        chat.append(issue)
    try:
        from issuer_files import ISSUER_FILES
        expected = set(ISSUER_FILES)
        available = {p.name for p in RAW.glob("*") if p.suffix in (".pdf", ".md") and p.is_file() and p.stat().st_size}
        if expected - available:
            chat.append("Missing or empty files in data/corpus/raw/: " + ", ".join(sorted(expected - available)))
        if available - expected:
            chat.append("Extra PDFs or Markdown files in data/corpus/raw/ may differ from the saved index.")
    except (OSError, ValueError, ImportError):
        chat.append("Could not check data/corpus/raw/ against app/issuer_files.py.")
    for path in ("evals/golden_set.yaml", "notebooks/learn/lab.py"):
        if not (ROOT / path).is_file():
            chat.append(f"Missing {path}.")

    for label, issues in (("Dashboard", dashboard), ("Ask my cards", chat)):
        print(label, "needs attention" if issues else "passed local checks")
        for issue in issues:
            print(" -", issue)
    if not dashboard:
        print("Start the dashboard with python -m streamlit run app/app.py. Chat is optional.")
    print("Before recording, confirm Pinecone index ask-my-cards, namespace learn, and try a live question.")
    print("This offline check cannot verify credentials, service access or index contents.")
    return 1 if dashboard or (args.live and chat) else 0


if __name__ == "__main__":
    raise SystemExit(main())
