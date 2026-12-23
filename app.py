"""
app.py
------
CodeMind AI - Main Streamlit Dashboard
PS-01: Multimodal RAG for Codebase-Wide Refactoring and Bug Localization.

Workflow implemented:
1. Upload a C/C++ project ZIP (or load the included sample project).
2. Safely extract & validate `.c`, `.cpp`, `.h`, `.hpp` files.
3. Parse AST structures using Tree-sitter.
4. Chunk meaningful code blocks & preserve filenames + line numbers.
5. Generate embeddings locally using Sentence Transformers.
6. Store vectors + metadata in ChromaDB.
7. Explore Overview, Semantic Search, Dependency Graphs, AI Explanations,
   Bug Localization, and Read-Only Refactoring Suggestions.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pandas as pd
import streamlit as st

from backend.ai_engine import explain_code_with_rag
from backend.bug_localizer import localize_bug
from backend.code_chunker import CodeChunk, chunk_project
from backend.code_parser import CodeSymbol, ParsedFileResult, parse_project_files, summarize_parsed_project
from backend.dependency_analyzer import (
    DependencyGraphBundle,
    build_dependency_graphs,
    explain_dependency_summary,
    format_dependency_context_for_llm,
    get_symbol_relationships,
)
from backend.embedding_engine import EmbeddingEngine
from backend.file_handler import ExtractionResult, ZipValidationError, extract_zip_safely, read_source_text
from backend.refactoring import suggest_refactoring
from backend.retrieval import CodeRetriever
from backend.vector_store import CodeVectorStore
from utils.config import (
    EMBEDDING_MODEL,
    MAX_UPLOAD_SIZE_MB,
    SAMPLE_PROJECT_DIR,
    SAMPLE_PROJECT_ZIP,
    get_llm_config,
)
from utils.multimodal_base import get_modality_status
from utils.ui_helpers import (
    apply_custom_theme,
    build_plotly_dependency_figure,
    render_hero,
    render_metric_card,
)

# ---------------------------------------------------------------------------
# Page Setup & Theme
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="CodeMind AI — C/C++ RAG Assistant",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_custom_theme()


# ---------------------------------------------------------------------------
# Cached Heavy Components (loaded once for speed)
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading local Sentence Transformers embedding model...")
def get_embedding_engine() -> EmbeddingEngine:
    return EmbeddingEngine(model_name=EMBEDDING_MODEL)


@st.cache_resource
def get_vector_store() -> CodeVectorStore:
    return CodeVectorStore()


def get_retriever() -> CodeRetriever:
    return CodeRetriever(get_embedding_engine(), get_vector_store())


# ---------------------------------------------------------------------------
# Helper: Full Indexing Pipeline (Stages 2 -> 3 -> 4 -> 7A)
# ---------------------------------------------------------------------------
def build_sample_zip_bytes() -> bytes:
    """Create a ZIP archive of `sample_project/` in memory (or read pre-built zip)."""
    if SAMPLE_PROJECT_ZIP.exists():
        return SAMPLE_PROJECT_ZIP.read_bytes()

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(SAMPLE_PROJECT_DIR.rglob("*")):
            if file_path.is_file():
                zf.write(file_path, arcname=file_path.relative_to(SAMPLE_PROJECT_DIR))
    return buffer.getvalue()


def run_indexing_pipeline(zip_bytes: bytes, filename: str) -> None:
    """Execute extraction, Tree-sitter parsing, chunking, embeddings, ChromaDB, and NetworkX."""
    with st.status("Processing C/C++ Repository...", expanded=True) as status:
        st.write("1/5 Validating and safely extracting ZIP archive...")
        extraction: ExtractionResult = extract_zip_safely(zip_bytes, filename)
        if not extraction.source_files:
            status.update(label="No C/C++ source files found", state="error")
            st.error("The uploaded ZIP does not contain any `.c`, `.cpp`, `.h`, or `.hpp` files.")
            return

        st.write(f"2/5 Parsing {len(extraction.source_files)} C/C++ file(s) with Tree-sitter...")
        parsed_files: list[ParsedFileResult] = parse_project_files(extraction.source_files)
        stats = summarize_parsed_project(parsed_files)

        st.write("3/5 Dividing source code into meaningful function/class chunks...")
        chunks: list[CodeChunk] = chunk_project(parsed_files)

        st.write(f"4/5 Generating local embeddings for {len(chunks)} chunk(s) and storing in ChromaDB...")
        embedder = get_embedding_engine()
        store = get_vector_store()
        texts = [c.text_for_embedding for c in chunks]
        embeddings = embedder.embed_texts(texts) if texts else []
        collection_name = store.index_chunks(extraction.project_id, chunks, embeddings, replace_existing=True)

        st.write("5/5 Building verified NetworkX dependency graphs...")
        dep_bundle: DependencyGraphBundle = build_dependency_graphs(parsed_files)

        # Collect flat symbol list for quick UI selectors
        all_symbols: list[CodeSymbol] = []
        for pf in parsed_files:
            all_symbols.extend(pf.symbols)

        # Save processed project in Streamlit session state
        st.session_state["project_extraction"] = extraction
        st.session_state["parsed_files"] = parsed_files
        st.session_state["project_stats"] = stats
        st.session_state["code_chunks"] = chunks
        st.session_state["collection_name"] = collection_name
        st.session_state["dependency_bundle"] = dep_bundle
        st.session_state["all_symbols"] = all_symbols

        status.update(
            label=f"Indexed '{extraction.project_name}' ({len(extraction.source_files)} files, {len(chunks)} chunks)",
            state="complete",
        )


def show_llm_setup_notice() -> None:
    """Display an honest banner when no LLM API key is configured."""
    cfg = get_llm_config()
    if cfg.is_ready():
        st.markdown(
            f'<span class="cm-badge cm-badge-ok">LLM Ready</span> '
            f'<span class="cm-badge cm-badge-cyan">Provider: {cfg.provider}</span> '
            f'<span class="cm-badge cm-badge-cyan">Model: {cfg.model}</span>',
            unsafe_allow_html=True,
        )
    else:
        st.warning(
            f"**LLM API key not configured** (current provider: `{cfg.provider}`). "
            "ZIP upload, Tree-sitter parsing, ChromaDB semantic search, and NetworkX dependency "
            "graphs work 100% locally. To enable real AI explanations, bug analysis, and refactoring:\n"
            "1. Copy `.env.example` to `.env`.\n"
            "2. Set `LLM_PROVIDER` (`gemini`, `groq`, `openai`, or `ollama`).\n"
            "3. Set `LLM_API_KEY` (not required for local `ollama`) and restart the app."
        )


def require_project_loaded() -> bool:
    """Guard pages that require an indexed repository."""
    if "project_extraction" not in st.session_state:
        st.info("No project indexed yet. Go to **Project Upload** and upload a ZIP file or click **Load Sample Project**.")
        return False
    return True


# ---------------------------------------------------------------------------
# Sidebar Navigation
# ---------------------------------------------------------------------------
PAGES = [
    "Project Upload",
    "Repository Overview",
    "Code Search",
    "Ask AI",
    "Bug Localization",
    "Refactoring Suggestions",
    "Dependency Graph",
]

with st.sidebar:
    st.markdown("## 🧠 CodeMind AI")
    st.caption("PS-01 · C/C++ RAG Assistant")
    st.divider()

    selected_page = st.radio("Navigation", PAGES, index=0, key="cm_nav_page")

    st.divider()
    st.markdown("### Active Project")
    if "project_extraction" in st.session_state:
        ext: ExtractionResult = st.session_state["project_extraction"]
        stats = st.session_state["project_stats"]
        st.success(f"**{ext.project_name}**")
        st.caption(f"{stats['files']} files · {stats['functions']} functions · {len(st.session_state['code_chunks'])} chunks")
    else:
        st.caption("None loaded yet.")

    st.divider()
    st.markdown("### LLM Status")
    llm_cfg = get_llm_config()
    if llm_cfg.is_ready():
        st.caption(f"🟢 Connected: `{llm_cfg.provider}` / `{llm_cfg.model}`")
    else:
        st.caption(f"🟡 Setup needed (`{llm_cfg.provider}`)")
        st.caption("Configure `.env` (no keys shown in UI).")

    st.divider()
    st.caption("Embeddings: `" + EMBEDDING_MODEL + "` (local)")
    st.caption("Vector DB: ChromaDB (local)")


# ---------------------------------------------------------------------------
# Main Hero Banner
# ---------------------------------------------------------------------------
render_hero(
    "CodeMind AI",
    "Multimodal-Ready RAG Assistant for C/C++ Codebase Understanding, Bug Localization & Safe Refactoring",
)


# ---------------------------------------------------------------------------
# PAGE 1: Project Upload
# ---------------------------------------------------------------------------
if selected_page == "Project Upload":
    st.subheader("1. Upload & Index a C/C++ Project")
    st.write(
        "Upload a `.zip` file containing your C/C++ project (`.c`, `.cpp`, `.h`, `.hpp`). "
        "CodeMind AI safely validates and extracts the archive (blocking path traversal and oversized ZIPs), "
        "ignores folders like `build/`, `dist/`, and `node_modules/`, and **never executes uploaded code**."
    )

    col_up, col_demo = st.columns([2, 1])

    with col_up:
        uploaded = st.file_uploader(
            f"Choose a C/C++ project ZIP (max {MAX_UPLOAD_SIZE_MB} MB)",
            type=["zip"],
            help="Contains .c, .cpp, .h, .hpp source/header files.",
        )
        if uploaded is not None:
            if st.button("Analyze & Index Uploaded ZIP", type="primary"):
                try:
                    run_indexing_pipeline(uploaded.getvalue(), uploaded.name)
                except ZipValidationError as exc:
                    st.error(f"ZIP Security / Validation Error: {exc}")
                except Exception as exc:
                    st.error(f"Unexpected error while processing ZIP: {exc}")

    with col_demo:
        st.markdown("#### Quick Test")
        st.caption("Try our included Student Grade & Calculator C/C++ project (with intentional bugs).")
        if SAMPLE_PROJECT_DIR.exists():
            if st.button("Load Sample Project"):
                try:
                    sample_bytes = build_sample_zip_bytes()
                    run_indexing_pipeline(sample_bytes, "sample_project.zip")
                except Exception as exc:
                    st.error(f"Failed to load sample project: {exc}")

    if "project_extraction" in st.session_state:
        ext = st.session_state["project_extraction"]
        stats = st.session_state["project_stats"]

        st.divider()
        st.markdown(f"### Extracted Structure: `{ext.project_name}`")

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_metric_card("C/C++ Files", stats["files"])
        with c2:
            render_metric_card("Chunks Indexed", len(st.session_state["code_chunks"]))
        with c3:
            render_metric_card("Ignored Files", ext.ignored_files_count)
        with c4:
            render_metric_card("Unsupported Files", ext.unsupported_files_count)

        if ext.warnings:
            with st.expander(f"Extraction & File Warnings ({len(ext.warnings)})"):
                for warn in ext.warnings:
                    st.warning(warn)

        col_tree, col_preview = st.columns([1, 1.3])
        with col_tree:
            st.markdown("#### Project File Tree")
            st.code(ext.file_tree_text, language="text")

        with col_preview:
            st.markdown("#### Source File Viewer (Read-Only)")
            file_map = {f.relative_path: f for f in ext.source_files}
            chosen = st.selectbox("Select a file to inspect", list(file_map.keys()))
            if chosen:
                text, warn = read_source_text(file_map[chosen].absolute_path)
                if warn:
                    st.warning(warn)
                lang = "cpp" if file_map[chosen].extension in {".cpp", ".cc", ".cxx", ".hpp"} else "c"
                st.code(text or "(empty file)", language=lang, line_numbers=True)


# ---------------------------------------------------------------------------
# PAGE 2: Repository Overview
# ---------------------------------------------------------------------------
elif selected_page == "Repository Overview":
    st.subheader("2. Repository Overview & Multimodal Readiness")
    if require_project_loaded():
        stats = st.session_state["project_stats"]
        parsed_files: list[ParsedFileResult] = st.session_state["parsed_files"]
        chunks: list[CodeChunk] = st.session_state["code_chunks"]

        c1, c2, c3, c4, c5 = st.columns(5)
        with c1:
            render_metric_card("Files", stats["files"])
        with c2:
            render_metric_card("Lines of Code", stats["lines"])
        with c3:
            render_metric_card("Functions", stats["functions"])
        with c4:
            render_metric_card("Classes / Structs", stats["classes"] + stats["structs"])
        with c5:
            render_metric_card("RAG Chunks", len(chunks))

        if stats["files_with_syntax_errors"] > 0:
            st.warning(
                f"{stats['files_with_syntax_errors']} file(s) had partial syntax errors detected by Tree-sitter. "
                "Parsing completed safely without crashing."
            )

        st.markdown("### Parsed Code Structures (Tree-sitter AST)")
        rows = []
        for pf in parsed_files:
            for sym in pf.symbols:
                rows.append(
                    {
                        "File": sym.file_path,
                        "Type": sym.symbol_type,
                        "Name": sym.name,
                        "Lines": f"{sym.start_line}-{sym.end_line}",
                        "Language": sym.language.upper(),
                        "Calls Made": ", ".join(sym.calls) if sym.calls else "-",
                    }
                )
        if rows:
            st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
        else:
            st.info("No functions, classes, or variables were extracted (files may contain only macros or comments).")

        st.markdown("### Per-File Summary")
        file_rows = [
            {
                "File": pf.file_path,
                "Language": pf.language.upper(),
                "Lines": pf.line_count,
                "Symbols": len(pf.symbols),
                "#includes": len(pf.includes),
                "Syntax Errors": pf.error_count,
            }
            for pf in parsed_files
        ]
        st.dataframe(pd.DataFrame(file_rows), width="stretch", hide_index=True)

        st.divider()
        st.markdown("### Multimodal RAG Status (Honest Capability Report)")
        st.caption(
            "Version 1.0 implements code and text RAG reliably. The architecture (`utils/multimodal_base.py`) "
            "is designed to plug in diagrams, screenshots, and PDF specs later."
        )
        st.dataframe(pd.DataFrame(get_modality_status()), width="stretch", hide_index=True)


# ---------------------------------------------------------------------------
# PAGE 3: Semantic Code Search
# ---------------------------------------------------------------------------
elif selected_page == "Code Search":
    st.subheader("3. Semantic Code Search (ChromaDB + Sentence Transformers)")
    st.write(
        "Ask in plain English to find relevant C/C++ functions or blocks by **meaning**, "
        "not just exact keyword matching."
    )

    if require_project_loaded():
        ext: ExtractionResult = st.session_state["project_extraction"]

        col_q, col_f, col_k = st.columns([3, 1.1, 0.9])
        with col_q:
            query = st.text_input(
                "Search query (plain English)",
                placeholder="e.g. function that calculates student average marks",
            )
        with col_f:
            sym_filter = st.selectbox("Filter type", ["All", "function", "class", "struct", "variable", "file_block"])
        with col_k:
            top_k = st.slider("Top results", min_value=1, max_value=10, value=5)

        if st.button("Search Codebase", type="primary") or query:
            if not query.strip():
                st.warning("Enter a search phrase first.")
            else:
                retriever = get_retriever()
                filter_arg = None if sym_filter == "All" else sym_filter
                with st.spinner("Searching semantic vectors in ChromaDB..."):
                    results = retriever.search(ext.project_id, query, top_k=top_k, symbol_type=filter_arg)

                if not results:
                    st.info("No matching code chunks found with the selected filter.")
                else:
                    st.markdown(f"#### Showing {len(results)} most similar code chunk(s)")
                    for rank, chunk in enumerate(results, start=1):
                        with st.expander(
                            f"#{rank}  {chunk.reference_label}  ·  {chunk.symbol_type} `{chunk.symbol_name}`  "
                            f"·  Similarity: {chunk.similarity:.1%}",
                            expanded=(rank <= 2),
                        ):
                            st.markdown(
                                f'<span class="cm-badge cm-badge-cyan">Similarity: {chunk.similarity:.2%}</span>'
                                f'<span class="cm-badge cm-badge-ok">{chunk.match_reason}</span>'
                                f'<span class="cm-badge cm-badge-cyan">{chunk.language.upper()}</span>',
                                unsafe_allow_html=True,
                            )
                            if chunk.calls:
                                st.caption(f"Calls made inside this symbol: `{', '.join(chunk.calls)}`")
                            st.code(chunk.code, language=chunk.language, line_numbers=False)


# ---------------------------------------------------------------------------
# PAGE 4: Ask AI (RAG Explanation)
# ---------------------------------------------------------------------------
elif selected_page == "Ask AI":
    st.subheader("4. Ask AI About Your Codebase (RAG)")
    show_llm_setup_notice()

    if require_project_loaded():
        ext: ExtractionResult = st.session_state["project_extraction"]
        dep_bundle: DependencyGraphBundle = st.session_state["dependency_bundle"]

        question = st.text_area(
            "Ask a question about the uploaded C/C++ project",
            placeholder="e.g. How does Student::print_report compute and display the student's average and highest mark?",
            height=100,
        )
        top_k = st.slider("Context chunks to retrieve", min_value=1, max_value=8, value=4)

        if st.button("Ask CodeMind AI", type="primary"):
            if not question.strip():
                st.warning("Please type a question first.")
            else:
                retriever = get_retriever()
                with st.spinner("Retrieving relevant code chunks and calling LLM..."):
                    chunks = retriever.search(ext.project_id, question, top_k=top_k)
                    dep_ctx = format_dependency_context_for_llm(
                        dep_bundle, [(c.file_path, c.symbol_name) for c in chunks]
                    )
                    ai_resp = explain_code_with_rag(question, chunks, dependency_context=dep_ctx)

                st.markdown("### AI Explanation")
                if ai_resp.ok:
                    st.markdown(ai_resp.content)
                    st.caption(f"Generated using `{ai_resp.provider}` / `{ai_resp.model}` from {len(chunks)} retrieved chunk(s).")
                else:
                    if ai_resp.setup_required:
                        st.info(ai_resp.error_message)
                    else:
                        st.error(ai_resp.error_message)

                st.markdown("### Retrieved Source Context (Used for RAG)")
                for chunk in chunks:
                    with st.expander(f"{chunk.reference_label} — `{chunk.symbol_name}` ({chunk.similarity:.1%} match)"):
                        st.code(chunk.code, language=chunk.language)
                if dep_ctx:
                    with st.expander("Verified Dependency Context Included"):
                        st.markdown(dep_ctx)


# ---------------------------------------------------------------------------
# PAGE 5: Bug Localization
# ---------------------------------------------------------------------------
elif selected_page == "Bug Localization":
    st.subheader("5. Bug Localization & Error Investigation")
    show_llm_setup_notice()
    st.write(
        "Paste a compiler error (GCC/Clang/MSVC), crash symptom, or unexpected output. "
        "CodeMind AI retrieves matching code, checks verified NetworkX callers/callees, "
        "and separates **confirmed** issues from **suspected** bug locations."
    )

    if require_project_loaded():
        ext: ExtractionResult = st.session_state["project_extraction"]
        dep_bundle: DependencyGraphBundle = st.session_state["dependency_bundle"]

        error_text = st.text_area(
            "Compiler error, warning, or unexpected behavior description",
            placeholder="e.g. Program crashes with SIGFPE / division by zero or wrong average score 80 instead of 80.8 when running main.cpp",
            height=120,
        )
        top_k = st.slider("Candidate code chunks to inspect", min_value=2, max_value=8, value=5)

        if st.button("Investigate Bug", type="primary"):
            if not error_text.strip():
                st.warning("Please enter an error message or describe the unexpected behavior.")
            else:
                retriever = get_retriever()
                with st.spinner("Tracing error hints, retrieving code, and analyzing dependencies..."):
                    result = localize_bug(
                        project_id=ext.project_id,
                        error_description=error_text,
                        retriever=retriever,
                        dependency_bundle=dep_bundle,
                        top_k=top_k,
                        call_llm=True,
                    )

                if result.error_hints:
                    st.markdown("### Parsed File / Line Hints")
                    for hint in result.error_hints:
                        ln_str = f"line {hint.line_number}" if hint.line_number else "line not specified"
                        st.markdown(
                            f"- `{hint.file_hint}` ({ln_str})"
                            + (f" — {hint.message}" if hint.message else "")
                        )

                st.markdown("### Investigation Analysis")
                if result.ai_response.ok:
                    st.markdown(result.ai_response.content)
                    st.caption(
                        f"Generated by `{result.ai_response.provider}` / `{result.ai_response.model}`. "
                        "Always verify suspected locations by compiling and testing."
                    )
                else:
                    if result.ai_response.setup_required:
                        st.info(result.ai_response.error_message)
                    else:
                        st.error(result.ai_response.error_message)

                st.markdown("### Suspected Candidate Code Sections (RAG Retrieval)")
                for idx, chunk in enumerate(result.retrieved_chunks, start=1):
                    with st.expander(
                        f"Candidate #{idx}: {chunk.reference_label} · `{chunk.symbol_name}` ({chunk.similarity:.1%} similarity)",
                        expanded=(idx <= 2),
                    ):
                        st.code(chunk.code, language=chunk.language)

                if result.dependency_context:
                    with st.expander("Verified Dependency Relationships"):
                        st.markdown(result.dependency_context)


# ---------------------------------------------------------------------------
# PAGE 6: Refactoring Suggestions
# ---------------------------------------------------------------------------
elif selected_page == "Refactoring Suggestions":
    st.subheader("6. Read-Only Refactoring Suggestions")
    show_llm_setup_notice()
    st.caption("Safety guarantee: Original uploaded project files are NEVER modified automatically.")

    if require_project_loaded():
        all_symbols: list[CodeSymbol] = st.session_state["all_symbols"]
        dep_bundle: DependencyGraphBundle = st.session_state["dependency_bundle"]

        refactorable = [s for s in all_symbols if s.symbol_type in {"function", "class", "struct"}]
        if not refactorable:
            st.info("No functions, classes, or structs were parsed to refactor.")
        else:
            labels = [
                f"{s.file_path}  ::  {s.symbol_type} {s.name}  (Lines {s.start_line}-{s.end_line})"
                for s in refactorable
            ]
            chosen_idx = st.selectbox(
                "Select a function, class, or struct to review",
                range(len(labels)),
                format_func=lambda i: labels[i],
            )
            selected_sym = refactorable[chosen_idx]

            focus_goal = st.text_input(
                "Refactoring goal",
                value="Improve safety (bounds/null/zero checks), readability, and maintainability",
            )

            st.markdown("#### Currently Selected Original Code")
            st.code(selected_sym.code, language=selected_sym.language)

            if st.button("Generate Refactoring Suggestion", type="primary"):
                with st.spinner("Reviewing code & dependencies with LLM..."):
                    res = suggest_refactoring(
                        symbol=selected_sym,
                        focus_goal=focus_goal,
                        dependency_bundle=dep_bundle,
                    )

                if res.ai_response and not res.ai_response.ok:
                    if res.ai_response.setup_required:
                        st.info(res.ai_response.error_message)
                    else:
                        st.error(res.ai_response.error_message)
                else:
                    st.success(res.summary)
                    col_orig, col_new = st.columns(2)
                    with col_orig:
                        st.markdown(f"#### Original (`{res.file_path}`)")
                        st.code(res.original_code, language=res.language)
                    with col_new:
                        st.markdown("#### Suggested Refactored Version (Read-Only)")
                        st.code(res.refactored_code, language=res.language)

                    if res.changes:
                        st.markdown("### Why These Changes Help")
                        for note in res.changes:
                            st.markdown(f"- **{note.title}:** {note.reason}")

                    if res.dependency_context:
                        with st.expander("Verified Dependencies Checked for Compatibility"):
                            st.markdown(res.dependency_context)


# ---------------------------------------------------------------------------
# PAGE 7: Dependency Graph
# ---------------------------------------------------------------------------
elif selected_page == "Dependency Graph":
    st.subheader("7. Verified Dependency Analysis (NetworkX)")
    st.write(
        "All edges below come **strictly** from parsed `#include \"...\"` directives and function calls "
        "found inside the C/C++ source code. No relationships are invented."
    )

    if require_project_loaded():
        dep_bundle: DependencyGraphBundle = st.session_state["dependency_bundle"]

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_metric_card("File Nodes", dep_bundle.file_graph.number_of_nodes())
        with c2:
            render_metric_card("Include Edges", dep_bundle.file_graph.number_of_edges())
        with c3:
            render_metric_card("Function Nodes", dep_bundle.function_graph.number_of_nodes())
        with c4:
            render_metric_card("Call Edges", dep_bundle.function_graph.number_of_edges())

        tab_files, tab_funcs, tab_explain = st.tabs(
            ["File Include Graph", "Function Call Graph", "Plain-English Relationships"]
        )

        with tab_files:
            fig_files = build_plotly_dependency_figure(
                dep_bundle.file_graph,
                "File Include Dependencies (A → B means A #includes B)",
            )
            st.plotly_chart(fig_files, width="stretch")
            st.caption("White nodes = header files (.h/.hpp) · Cyan nodes = source files (.c/.cpp)")

        with tab_funcs:
            fig_funcs = build_plotly_dependency_figure(
                dep_bundle.function_graph,
                "Function Call Dependencies (F → G means F calls G)",
            )
            st.plotly_chart(fig_funcs, width="stretch")

        with tab_explain:
            sentences = explain_dependency_summary(dep_bundle)
            if not sentences:
                st.info("No internal `#include` or function call edges were found in this repository.")
            else:
                for s in sentences:
                    st.markdown(f"- {s}")

        # Quick symbol inspector
        st.divider()
        st.markdown("### Inspect Dependencies for a Specific Function")
        all_symbols: list[CodeSymbol] = st.session_state["all_symbols"]
        funcs = [s for s in all_symbols if s.symbol_type == "function"]
        if funcs:
            chosen_f = st.selectbox(
                "Choose a function",
                range(len(funcs)),
                format_func=lambda i: f"{funcs[i].file_path} :: {funcs[i].name}",
            )
            sym = funcs[chosen_f]
            rel = get_symbol_relationships(dep_bundle, sym.file_path, sym.name)
            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown(f"**Callers of `{sym.name}`:**")
                st.write(rel["callers"] or ["(None found in repository)"])
                st.markdown(f"**Files including `{sym.file_path}`:**")
                st.write(rel["file_included_by"] or ["(None found in repository)"])
            with col_b:
                st.markdown(f"**Functions called by `{sym.name}`:**")
                st.write(rel["callees"] or ["(None found in repository)"])
                st.markdown(f"**Headers included by `{sym.file_path}`:**")
                st.write(rel["file_includes"] or ["(None found in repository)"])
