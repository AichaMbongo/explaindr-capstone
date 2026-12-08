"""Vercel ASGI entrypoint; models and records are never static web assets."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import create_app

app = create_app()
