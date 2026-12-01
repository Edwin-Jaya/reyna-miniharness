from miniharness.tools.calculator import Calculator
from miniharness.tools.read_file import ReadFile
from miniharness.tools.registry import ToolRegistry
from pathlib import Path

def build_default_registry(workspace: Path|None = None) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(Calculator())
    registry.register(ReadFile(workspace=workspace))
    return registry