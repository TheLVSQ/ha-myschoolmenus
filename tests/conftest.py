"""Load api.py/const.py without importing Home Assistant (the package __init__ needs it)."""
import importlib.util
import sys
import types
from pathlib import Path

import pytest

SRC = Path(__file__).parent.parent / "custom_components" / "myschoolmenus"
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="session")
def api():
    pkg = types.ModuleType("msm")
    pkg.__path__ = [str(SRC)]
    sys.modules["msm"] = pkg
    for name in ("const", "api"):
        spec = importlib.util.spec_from_file_location(f"msm.{name}", SRC / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[f"msm.{name}"] = mod
        spec.loader.exec_module(mod)
    return sys.modules["msm.api"]
