"""Stages 4 & 5 Tests: Embeddings, ChromaDB storage, and semantic retrieval accuracy."""

from pathlib import Path

from backend.code_chunker import chunk_project
from backend.code_parser import parse_project_files
from backend.embedding_engine import EmbeddingEngine
from backend.file_handler import scan_project_directory
from backend.retrieval import CodeRetriever
from backend.vector_store import CodeVectorStore
from utils.config import SAMPLE_PROJECT_DIR


def test_end_to_end_embedding_chromadb_and_semantic_search(tmp_path: Path):
    scan = scan_project_directory(SAMPLE_PROJECT_DIR, "test_sample_rag", "sample_project")
    assert len(scan.source_files) >= 6

    parsed = parse_project_files(scan.source_files)
    chunks = chunk_project(parsed)
    assert len(chunks) >= 8

    embedder = EmbeddingEngine()
    vectors = embedder.embed_texts([c.text_for_embedding for c in chunks])
    assert len(vectors) == len(chunks)
    assert len(vectors[0]) > 100

    store = CodeVectorStore(persist_dir=tmp_path / "chroma")
    store.index_chunks(scan.project_id, chunks, vectors, replace_existing=True)
    assert store.count_chunks(scan.project_id) == len(chunks)

    retriever = CodeRetriever(embedder, store)

    # Query 1: Natural English search for average calculation
    hits_avg = retriever.search(scan.project_id, "calculate average score from integer array", top_k=3)
    assert hits_avg
    assert any(h.symbol_name == "compute_average" for h in hits_avg)

    # Query 2: Natural English search for largest number in array
    hits_max = retriever.search(scan.project_id, "find maximum element in array loop", top_k=3)
    assert hits_max
    assert any(h.symbol_name == "find_max" for h in hits_max)

    # Query 3: Division by zero investigation
    hits_div = retriever.search(scan.project_id, "division by zero numerator denominator crash", top_k=3)
    assert hits_div
    assert any(h.symbol_name == "divide_numbers" for h in hits_div)
