import importlib.util
from pathlib import Path

_p = Path(__file__).resolve().parents[1] / "[...slug].py"
_spec = importlib.util.spec_from_file_location("pharma_root_app", _p)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
app = _mod.app
