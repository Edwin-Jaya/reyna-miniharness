import pytest

from miniharness.tools.calculator import Calculator
from miniharness.tools.read_file import ReadFile
from miniharness.schemas import ToolCall
from miniharness.tools import build_default_registry


def test_calculator_basic():
    assert Calculator().run("12 * 7 + 3") == "87"


def test_calculator_rejects_code():
    with pytest.raises(ValueError):
        Calculator().run("__import__('os').system('ls')")


def test_calculator_rejects_huge_exponent():
    with pytest.raises(ValueError):
        Calculator().run("9 ** 9999")


def test_calculator_rejects_complex_result():
    with pytest.raises(ValueError):
        Calculator().run("(-8) ** 0.5")


@pytest.mark.parametrize("expression", ["1e308 * 10", "1e308*10 - 1e308*10"])
def test_calculator_rejects_non_finite_result(expression):
    with pytest.raises(ValueError):
        Calculator().run(expression)


def test_calculator_allows_huge_whole_numbers():
    assert Calculator().run("10**100 * 10**100 * 10**100 * 10**100") == str(10**400)


def test_read_file_reads_inside_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr("miniharness.tools.read_file.WORKSPACE", tmp_path)
    (tmp_path / "note.txt").write_text("hello")
    assert ReadFile().run("note.txt") == "hello"


def test_read_file_blocks_path_traversal(tmp_path, monkeypatch):
    monkeypatch.setattr("miniharness.tools.read_file.WORKSPACE", tmp_path)
    with pytest.raises(PermissionError):
        ReadFile().run("../../etc/passwd")

def test_read_file_uses_given_workspace(tmp_path):
    (tmp_path/"note.txt").write_text("hello")
    assert ReadFile(workspace=tmp_path).run("note.txt") == "hello"
    
def test_read_file_given_workspace_blocks_traversal(tmp_path):
    with pytest.raises(PermissionError):
        ReadFile(workspace=tmp_path).run("../secret.txt")
        
def test_registry_passes_workspace_to_read_file(tmp_path):
    (tmp_path / "note.txt").write_text("hello")
    registry = build_default_registry(workspace=tmp_path)
    result = registry.dispatch(
        ToolCall(id="call_1", name="read_file", arguments={"path": "note.txt"})
    )
    assert result.is_error is False
    assert result.content == "hello"