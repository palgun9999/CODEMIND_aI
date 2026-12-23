"""
utils/multimodal_base.py
------------------------
Extensible Multimodal RAG interface for CodeMind AI (PS-01).

HONEST STATUS:
- IMPLEMENTED (v1.0): C/C++ source code & text chunk processing via Tree-sitter.
- PLANNED (NOT YET IMPLEMENTED):
    * Architecture diagrams / flowchart image understanding (OCR + vision LLM)
    * Screenshot error extraction
    * PDF / Markdown design specification RAG

Having this clean base interface lets future contributors plug in image or
document processors without rewriting the embedding or vector store layers.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ModalityRecord:
    """Unified record format stored in ChromaDB across future modalities."""

    record_id: str
    modality: str  # "code" (active), "diagram" (planned), "document" (planned)
    text_content: str
    source_path: str
    start_line: int = 0
    end_line: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


class ModalityProcessor(ABC):
    """Abstract contract for any processor that turns a file into ModalityRecords."""

    modality_name: str = "unknown"
    is_implemented: bool = False

    @abstractmethod
    def can_process(self, file_path: Path) -> bool:
        """Return True if this processor supports the given file."""

    @abstractmethod
    def extract_records(self, file_path: Path, relative_path: str) -> list[ModalityRecord]:
        """Convert a file into text records ready for embedding and retrieval."""


class DiagramProcessorPlaceholder(ModalityProcessor):
    """Placeholder for future architecture diagram / screenshot RAG support."""

    modality_name = "diagram"
    is_implemented = False
    supported_extensions = {".png", ".jpg", ".jpeg", ".webp", ".svg"}

    def can_process(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in self.supported_extensions

    def extract_records(self, file_path: Path, relative_path: str) -> list[ModalityRecord]:
        raise NotImplementedError(
            "Diagram/image understanding is NOT implemented in CodeMind AI v1.0. "
            "Future versions can plug in a Vision-Language Model or OCR pipeline here."
        )


class DocumentProcessorPlaceholder(ModalityProcessor):
    """Placeholder for future PDF / DOCX / Markdown technical specification RAG."""

    modality_name = "document"
    is_implemented = False
    supported_extensions = {".pdf", ".docx", ".md", ".txt"}

    def can_process(self, file_path: Path) -> bool:
        return file_path.suffix.lower() in self.supported_extensions

    def extract_records(self, file_path: Path, relative_path: str) -> list[ModalityRecord]:
        raise NotImplementedError(
            "Technical document / PDF RAG is NOT implemented in CodeMind AI v1.0. "
            "Future versions can plug in a PDF text extractor (e.g., pypdf) here."
        )


def get_modality_status() -> list[dict[str, str]]:
    """Return an honest summary table of modality support for the dashboard."""
    return [
        {
            "Modality": "C / C++ Source Code (.c, .cpp, .h, .hpp)",
            "Status": "Implemented",
            "Engine": "Tree-sitter + Sentence Transformers + ChromaDB",
        },
        {
            "Modality": "Compiler Errors & Text Queries",
            "Status": "Implemented",
            "Engine": "Semantic RAG + Regex Error Parser + NetworkX",
        },
        {
            "Modality": "Architecture Diagrams & Screenshots",
            "Status": "Planned (Architecture Ready)",
            "Engine": "DiagramProcessorPlaceholder (Not yet implemented)",
        },
        {
            "Modality": "PDF / Technical Design Docs",
            "Status": "Planned (Architecture Ready)",
            "Engine": "DocumentProcessorPlaceholder (Not yet implemented)",
        },
    ]
