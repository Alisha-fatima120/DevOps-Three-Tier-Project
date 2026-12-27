"""Loads backend/app.py or frontend/app.py. Both files have the same module name."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def load_app(monkeypatch):
    def load(tier):
        name = f"{tier}_app"
        spec = importlib.util.spec_from_file_location(name, ROOT / tier / "app.py")
        module = importlib.util.module_from_spec(spec)
        # Flask looks the module up by name to find its templates folder
        monkeypatch.setitem(sys.modules, name, module)
        spec.loader.exec_module(module)
        return module
    return load
