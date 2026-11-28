"""Optional private-core loader.

When ``sector_ai_privacy_casebook_core`` is installed it may provide ``score(report)``
(answer-keyed choice scoring). Set ``CASEBOOK_NO_CORE=1`` to force the public defaults.
"""

from __future__ import annotations

import importlib
import os
from types import ModuleType


def load_core() -> ModuleType | None:
    if os.environ.get("CASEBOOK_NO_CORE") == "1":
        return None
    try:
        return importlib.import_module("sector_ai_privacy_casebook_core")
    except ImportError:
        return None


def core_status() -> str:
    core = load_core()
    return "not installed (public defaults)" if core is None else f"installed ({getattr(core, '__version__', '?')})"
