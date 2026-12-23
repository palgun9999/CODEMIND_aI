"""Stages 6 & 7 Tests: Dependency graph accuracy, bug hint parser, AI config guard, refactoring JSON parser."""

from backend.ai_engine import generate_completion
from backend.bug_localizer import extract_error_hints
from backend.code_parser import parse_project_files
from backend.dependency_analyzer import build_dependency_graphs, get_symbol_relationships
from backend.file_handler import scan_project_directory
from backend.refactoring import _parse_refactoring_json
from utils.config import SAMPLE_PROJECT_DIR


def test_dependency_graph_only_records_real_edges():
    scan = scan_project_directory(SAMPLE_PROJECT_DIR, "dep_test", "sample_project")
    parsed = parse_project_files(scan.source_files)
    bundle = build_dependency_graphs(parsed)

    # Verify real #include edges from sample_project
    assert bundle.file_graph.has_edge("src/main.cpp", "include/student.hpp")
    assert bundle.file_graph.has_edge("src/main.cpp", "include/calculator.h")
    assert bundle.file_graph.has_edge("src/student.cpp", "include/array_utils.h")

    # Verify real function call edges from sample_project
    rel_avg = get_symbol_relationships(bundle, "src/calculator.c", "compute_average")
    assert "src/student.cpp::Student::get_average" in rel_avg["callers"]

    rel_main = get_symbol_relationships(bundle, "src/main.cpp", "main")
    assert "src/calculator.c::divide_numbers" in rel_main["callees"]

    # Ensure unrelated functions do NOT have invented edges
    assert not bundle.function_graph.has_edge("src/calculator.c::add_numbers", "src/array_utils.c::find_max")


def test_compiler_error_hint_extraction():
    gcc_err = "src/calculator.c:9:12: warning: division by zero [-Wdiv-by-zero]"
    hints = extract_error_hints(gcc_err)
    assert len(hints) == 1
    assert hints[0].file_hint == "src/calculator.c"
    assert hints[0].line_number == 9

    msvc_err = "src\\student.cpp(10): warning C4996: 'strcpy'"
    hints2 = extract_error_hints(msvc_err)
    assert len(hints2) == 1
    assert hints2[0].line_number == 10


def test_ai_engine_returns_setup_message_without_api_key(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_API_KEY", "")
    resp = generate_completion("sys", "user")
    assert resp.ok is False
    assert resp.setup_required is True
    assert ".env" in resp.error_message


def test_refactoring_json_parser_handles_code_fences():
    raw = '''```json
{
  "summary": "Added zero divisor guard.",
  "refactored_code": "float divide_numbers(int a, int b) { if (b == 0) return 0.0f; return (float)a / b; }",
  "changes": [
    {"title": "Zero check", "reason": "Prevents runtime division by zero crash."}
  ]
}
```'''
    summary, code, changes = _parse_refactoring_json(raw, "orig")
    assert "zero" in summary.lower()
    assert "b == 0" in code
    assert len(changes) == 1
