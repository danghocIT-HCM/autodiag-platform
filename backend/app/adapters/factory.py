from app.adapters.base import BaseDiagnosticAdapter
from app.adapters.elm327 import ELM327Adapter
from app.adapters.simulator import SimulatorAdapter
from app.core.config import settings

_simulator_singleton = SimulatorAdapter()
_elm327_singleton = ELM327Adapter()


def get_diagnostic_adapter() -> BaseDiagnosticAdapter:
    mode = settings.DIAG_MODE.strip().upper()
    if mode == "ELM327":
        return _elm327_singleton
    return _simulator_singleton