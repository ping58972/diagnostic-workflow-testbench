"""Run a deterministic synthetic workflow demo."""
import json

from . import Analyzer

now = [100.0]
analyzer = Analyzer(lambda: now[0])
analyzer.initialize()
analyzer.load_cartridge(200.0)
analyzer.start("SIM-DEMO")
result = analyzer.complete()
print(json.dumps({
    "state": analyzer.state.value,
    "sample_id": result.sample_id,
    "synthetic_signal": result.synthetic_signal,
    "completed_at": result.completed_at,
}, indent=2))
