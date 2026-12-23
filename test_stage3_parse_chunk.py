"""Stage 3 Tests: Tree-sitter C/C++ parsing and semantic chunking."""

from backend.code_chunker import chunk_parsed_file
from backend.code_parser import parse_source_code


def test_parses_c_functions_includes_and_calls():
    code = '''#include "calc.h"
#include <stdio.h>

int helper(int x) {
    return x * 2;
}

int compute(int a) {
    return helper(a) + 1;
}
'''
    parsed = parse_source_code(code, "src/calc.c", ".c")
    names = [s.name for s in parsed.symbols]
    assert "helper" in names
    assert "compute" in names
    assert not parsed.has_syntax_errors
    assert len(parsed.includes) == 2
    assert parsed.includes[0].is_local is True
    assert parsed.includes[1].is_local is False

    compute_sym = next(s for s in parsed.symbols if s.name == "compute")
    assert "helper" in compute_sym.calls
    assert compute_sym.start_line == 8

    chunks = chunk_parsed_file(parsed)
    assert len(chunks) == 2
    assert all(c.file_path == "src/calc.c" for c in chunks)


def test_parses_cpp_class_and_methods_and_handles_syntax_errors():
    broken_cpp = """
class Box {
public:
    int get_val() { return 42; }
};

int broken_func(int x {
    return x + ;
}
"""
    parsed = parse_source_code(broken_cpp, "src/box.cpp", ".cpp")
    # Must NOT crash and must flag syntax errors honestly
    assert parsed.has_syntax_errors is True
    assert parsed.error_count > 0
    names = [s.name for s in parsed.symbols]
    assert "Box" in names
    assert "Box::get_val" in names


def test_header_without_functions_creates_file_block_chunk():
    header = "#ifndef FOO_H\n#define FOO_H\n#define MAX_SIZE 10\n#endif\n"
    parsed = parse_source_code(header, "include/foo.h", ".h")
    chunks = chunk_parsed_file(parsed)
    assert len(chunks) == 1
    assert chunks[0].symbol_type == "file_block"
    assert chunks[0].start_line == 1
