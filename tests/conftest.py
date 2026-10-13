"""Load the HA-independent core modules without importing Home Assistant."""
import importlib
import sys
import types
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parents[1] / "custom_components" / "spotify_flex"

pkg = types.ModuleType("sfcore")
pkg.__path__ = [str(PKG_DIR)]
sys.modules["sfcore"] = pkg
for name in ("const", "normalize", "api"):
    importlib.import_module(f"sfcore.{name}")
