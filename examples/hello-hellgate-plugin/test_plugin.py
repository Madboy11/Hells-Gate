"""Unit tests for hello-hellgate-plugin Hell'sGate plugin."""
from pathlib import Path
from hellgate.plugins import validate_plugin_dir


def test_plugin_manifest_and_sandbox_probe() -> None:
    report = validate_plugin_dir(Path(__file__).resolve().parent, run_probe=True)
    assert report["ok"], report["errors"]
