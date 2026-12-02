"""Paths that work both in development and in the packaged desktop app."""

import os
import sys
from pathlib import Path


def resource_path(*parts: str) -> Path:
    """Return a read-only packaged resource or a development resource."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    return base.joinpath(*parts)


def user_data_path(filename: str) -> Path:
    """Return a writable per-user application-data path."""
    if os.getenv("EXPLAINDR_DATA_DIR"):
        base = Path(os.environ["EXPLAINDR_DATA_DIR"]).expanduser().resolve()
    elif getattr(sys, "frozen", False):
        base = Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "ExplainDR"
    else:
        base = Path(__file__).parent
    base.mkdir(parents=True, exist_ok=True)
    return base / filename
