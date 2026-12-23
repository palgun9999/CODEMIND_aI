"""Stage 2 Tests: Safe ZIP upload, extraction, path traversal defense, and file scanning."""

import io
import zipfile
from pathlib import Path

import pytest

from backend.file_handler import ZipValidationError, extract_zip_safely


def _make_zip(entries: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, content in entries.items():
            zf.writestr(name, content)
    return buf.getvalue()


def test_valid_cpp_zip_extraction_and_ignore_folders(tmp_path: Path):
    data = _make_zip(
        {
            "src/main.cpp": "int main() { return 0; }\n",
            "include/math.h": "int add(int a, int b);\n",
            "src/empty.c": "",
            "build/generated.cpp": "int ignored() { return 1; }\n",
            "node_modules/pkg/index.c": "int ignored2() { return 2; }\n",
            "README.md": "# docs",
        }
    )
    result = extract_zip_safely(data, "demo_repo.zip", destination_root=tmp_path)
    rel_paths = [f.relative_path for f in result.source_files]

    assert "src/main.cpp" in rel_paths
    assert "include/math.h" in rel_paths
    assert "src/empty.c" in rel_paths
    assert all("build/" not in p for p in rel_paths)
    assert all("node_modules/" not in p for p in rel_paths)
    assert result.unsupported_files_count == 1  # README.md
    assert any("Empty source file" in w for w in result.warnings)
    assert "demo_repo/" in result.file_tree_text


def test_blocks_path_traversal_zip_slip(tmp_path: Path):
    evil = _make_zip({"../evil.c": "int pwn() { return 0; }"})
    with pytest.raises(ZipValidationError):
        extract_zip_safely(evil, "evil.zip", destination_root=tmp_path)


def test_blocks_absolute_path_inside_zip(tmp_path: Path):
    evil = _make_zip({"/etc/passwd.c": "int x;"})
    with pytest.raises(ZipValidationError):
        extract_zip_safely(evil, "abs.zip", destination_root=tmp_path)


def test_rejects_non_zip_file(tmp_path: Path):
    with pytest.raises(ZipValidationError):
        extract_zip_safely(b"not a zip", "bad.zip", destination_root=tmp_path)
    with pytest.raises(ZipValidationError):
        extract_zip_safely(b"abc", "notes.txt", destination_root=tmp_path)
