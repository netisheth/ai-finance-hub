"""Run from the configured course checkout. Only macOS clipboard output is supported."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from getpass import getpass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import demo_live
import demo_policy as policy

TRIAL = "What does Amex Gold earn on eligible purchases at US supermarkets?"


def settings_text(config):
    lines = ["[public_demo]"]
    for name, value in config.items():
        lines.append(f"{name} = {json.dumps(value)}")
    return "\n".join(lines) + "\n"


def trial(config):
    # Each check fails closed. A failed check never prints the provider's response.
    stage = "OpenRouter. Check the key and its $5 monthly or one-time limit"
    try:
        policy.check_budget(config["openrouter_api_key"])
        stage = "Upstash. Check the REST URL and read/write REST token"
        if not policy.reserve(config):
            raise SystemExit("No slots left today. Try again after midnight UTC.")
        stage = "Pinecone. Check the ask-my-cards index and the 425 reviewed passages"
        pipeline = demo_live.pipeline_for(config)
        stage = "the live question. Check Voyage and OpenRouter access, credits and rate limits"
        answer = demo_live.backend.ask(TRIAL, None, pipeline=pipeline)
        if answer["refused"] or not any(s["cited"] for s in answer["sources"]):
            raise SystemExit("The test did not return a cited answer. Leave live mode off.")
    except Exception:
        raise SystemExit(f"Stopped at {stage}. No settings copied.") from None
    print("Test passed. The question returned a cited answer.")


def main():
    parser = argparse.ArgumentParser(description="Test one live question and copy Streamlit settings.")
    parser.add_argument("--copy", action="store_true", required=True,
                        help="Replace the Mac clipboard with private Streamlit settings after the test.")
    parser.parse_args()
    if sys.platform != "darwin" or not sys.stdin.isatty():
        raise SystemExit("Run this helper in Terminal on your Mac.")
    print("This tests one billable live question and copies secrets to the clipboard.")
    print("The public app can show excerpts from all nine files, including both Chase documents.")
    if input("Have you reviewed them and approved public excerpts? Type YES to continue: ").strip() != "YES":
        raise SystemExit("Live setup cancelled.")
    # The existing course loader reads .env locally. Export only two named keys.
    digest = demo_live.local_digest()
    if not os.getenv("VOYAGE_API_KEY") or not os.getenv("PINECONE_API_KEY"):
        raise SystemExit("Check VOYAGE_API_KEY and PINECONE_API_KEY in the course .env.")
    if input("Use the course Voyage and Pinecone keys in Streamlit? Type YES or enter separate keys: ").strip() == "YES":
        voyage = os.environ["VOYAGE_API_KEY"]
        pinecone = os.environ["PINECONE_API_KEY"]
    else:
        voyage = getpass("Voyage API key: ").strip()
        pinecone = getpass("Pinecone API key: ").strip()
    config = policy.validated_config({
        "enable_live": True, "corpus_approved": True, "corpus_sha256": digest,
        "voyage_api_key": voyage, "pinecone_api_key": pinecone,
        "openrouter_api_key": getpass("New OpenRouter demo key: ").strip(),
        "upstash_url": input("Upstash REST URL (https): ").strip(),
        "upstash_token": getpass("Upstash REST token (read/write): ").strip(),
        "daily_limit": policy.MAX_DAILY_LIMIT,
    })
    if not config:
        raise SystemExit("Check all keys and the Upstash HTTPS REST URL.")
    trial(config)
    subprocess.run(["/usr/bin/pbcopy"], input=settings_text(config), text=True, check=True,
                   env={"LANG": "en_US.UTF-8"})
    print("Paste the private clipboard into the app's Settings > Secrets, save, then clear the clipboard.")


if __name__ == "__main__":
    main()
