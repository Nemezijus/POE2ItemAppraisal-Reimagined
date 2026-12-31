"""Paths relative to the project, independent of the launch directory."""
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT / "data"
CACHE_DIR = PROJECT / "cache"
FONT_DIR = PROJECT / "assets" / "fonts" / "Jost"
