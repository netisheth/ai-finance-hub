"""Isolated demo entry point. No access to the regular app's unmetered handler."""
import sys
from pathlib import Path

APP = str(Path(__file__).resolve().parents[1] / "app")
if APP not in sys.path:
    sys.path.insert(0, APP)

from demo_policy import handle, options
from hub import render

render(handle, options=options())
