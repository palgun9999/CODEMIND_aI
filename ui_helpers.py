"""
utils/ui_helpers.py
-------------------
Visual styling (Navy Blue, White, and Cyan theme) and Plotly graph helpers
for the CodeMind AI Streamlit dashboard.
"""

from __future__ import annotations

import networkx as nx
import plotly.graph_objects as go
import streamlit as st

# Theme palette (Navy / White / Cyan)
NAVY_DARK = "#071529"
NAVY_MID = "#0E2444"
NAVY_CARD = "#132E54"
CYAN_PRIMARY = "#06B6D4"
CYAN_BRIGHT = "#22D3EE"
WHITE_TEXT = "#F8FAFC"
MUTED_TEXT = "#B6C8DF"
BORDER_SUBTLE = "#20426E"


def apply_custom_theme() -> None:
    """Inject clean Navy Blue, White, and Cyan CSS styling into Streamlit."""
    st.markdown(
        f"""
        <style>
            /* Transparent top bar matching navy theme */
            header[data-testid="stHeader"] {{
                background: rgba(7, 21, 41, 0.92) !important;
                border-bottom: 1px solid {BORDER_SUBTLE};
            }}

            /* Main app background */
            .stApp {{
                background: linear-gradient(180deg, {NAVY_DARK} 0%, {NAVY_MID} 100%);
                color: {WHITE_TEXT};
            }}

            /* Sidebar */
            section[data-testid="stSidebar"] {{
                background-color: #061121;
                border-right: 1px solid {BORDER_SUBTLE};
            }}
            section[data-testid="stSidebar"] p,
            section[data-testid="stSidebar"] span,
            section[data-testid="stSidebar"] label,
            section[data-testid="stSidebar"] h1,
            section[data-testid="stSidebar"] h2,
            section[data-testid="stSidebar"] h3 {{
                color: {WHITE_TEXT};
            }}

            /* Headings */
            h1, h2, h3, h4 {{
                color: #FFFFFF !important;
                font-weight: 700 !important;
            }}
            .stCaption, small {{
                color: {MUTED_TEXT} !important;
            }}

            /* Inline code pills */
            :not(pre) > code {{
                background-color: #0B2545 !important;
                color: #67E8F9 !important;
                border: 1px solid #1E4976 !important;
                padding: 2px 6px !important;
                border-radius: 5px !important;
                font-size: 0.88em !important;
            }}

            /* Brand hero banner */
            .cm-hero {{
                background: linear-gradient(135deg, #0D2B52 0%, #093557 55%, #074C66 100%);
                border: 1px solid {CYAN_PRIMARY};
                border-radius: 14px;
                padding: 18px 24px;
                margin-bottom: 18px;
                box-shadow: 0 6px 20px rgba(0, 0, 0, 0.25);
            }}
            .cm-hero h1 {{
                margin: 0 !important;
                font-size: 1.9rem !important;
                color: #FFFFFF !important;
            }}
            .cm-hero p {{
                margin: 6px 0 0 0 !important;
                color: #D7ECF8 !important;
                font-size: 0.98rem;
            }}

            /* Metric / info cards */
            .cm-card {{
                background-color: {NAVY_CARD};
                border: 1px solid {BORDER_SUBTLE};
                border-left: 4px solid {CYAN_PRIMARY};
                border-radius: 10px;
                padding: 14px 16px;
                margin-bottom: 12px;
            }}
            .cm-card-title {{
                color: {CYAN_BRIGHT};
                font-size: 0.78rem;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                margin-bottom: 4px;
                font-weight: 600;
            }}
            .cm-card-value {{
                color: #FFFFFF;
                font-size: 1.65rem;
                font-weight: 700;
                line-height: 1.2;
            }}

            /* Badges */
            .cm-badge {{
                display: inline-block;
                padding: 3px 10px;
                border-radius: 999px;
                font-size: 0.78rem;
                font-weight: 600;
                margin-right: 6px;
                margin-bottom: 4px;
            }}
            .cm-badge-cyan {{
                background-color: rgba(6, 182, 212, 0.18);
                border: 1px solid {CYAN_PRIMARY};
                color: #67E8F9;
            }}
            .cm-badge-ok {{
                background-color: rgba(16, 185, 129, 0.18);
                border: 1px solid #10B981;
                color: #6EE7B7;
            }}
            .cm-badge-warn {{
                background-color: rgba(245, 158, 11, 0.18);
                border: 1px solid #F59E0B;
                color: #FCD34D;
            }}

            /* Primary action buttons */
            .stButton > button {{
                background-color: {CYAN_PRIMARY} !important;
                color: #041524 !important;
                border: none !important;
                border-radius: 8px !important;
                font-weight: 700 !important;
                transition: all 0.15s ease;
            }}
            .stButton > button:hover {{
                background-color: {CYAN_BRIGHT} !important;
                color: #041524 !important;
            }}

            /* File uploader dropzone & its Browse/Upload button */
            section[data-testid="stFileUploaderDropzone"] {{
                background-color: {NAVY_CARD} !important;
                border: 1.5px dashed {CYAN_PRIMARY} !important;
                border-radius: 12px !important;
                color: {WHITE_TEXT} !important;
            }}
            section[data-testid="stFileUploaderDropzone"] span,
            section[data-testid="stFileUploaderDropzone"] small,
            section[data-testid="stFileUploaderDropzone"] div {{
                color: #E2EEFA !important;
            }}
            section[data-testid="stFileUploaderDropzone"] button {{
                background-color: {CYAN_PRIMARY} !important;
                color: #041524 !important;
                border: none !important;
                font-weight: 700 !important;
            }}
            section[data-testid="stFileUploaderDropzone"] button:hover {{
                background-color: {CYAN_BRIGHT} !important;
            }}

            /* Expanders */
            div[data-testid="stExpander"] {{
                background-color: {NAVY_CARD} !important;
                border: 1px solid {BORDER_SUBTLE} !important;
                border-radius: 10px !important;
                overflow: hidden;
            }}
            div[data-testid="stExpander"] summary {{
                background-color: #0F2748 !important;
                color: #FFFFFF !important;
            }}
            div[data-testid="stExpander"] summary:hover {{
                background-color: #16345E !important;
            }}
            div[data-testid="stExpander"] summary span,
            div[data-testid="stExpander"] summary p {{
                color: #FFFFFF !important;
            }}

            /* Alerts (info / success / warning / error) */
            div[data-testid="stAlert"] {{
                background-color: #10294A !important;
                border: 1px solid {BORDER_SUBTLE} !important;
                border-radius: 10px !important;
            }}
            div[data-testid="stAlert"] p,
            div[data-testid="stAlert"] span,
            div[data-testid="stAlert"] li {{
                color: #F1F5F9 !important;
            }}

            /* Code blocks */
            pre {{
                background-color: #061326 !important;
                border: 1px solid {BORDER_SUBTLE} !important;
                border-radius: 8px !important;
            }}

            /* Inputs */
            input, textarea {{
                background-color: #081A33 !important;
                color: #FFFFFF !important;
                border: 1px solid {BORDER_SUBTLE} !important;
            }}
            div[data-baseweb="select"] > div {{
                background-color: #081A33 !important;
                color: #FFFFFF !important;
                border-color: {BORDER_SUBTLE} !important;
            }}

            /* Active tab highlight in cyan */
            button[data-baseweb="tab"][aria-selected="true"] {{
                color: {CYAN_BRIGHT} !important;
                border-bottom-color: {CYAN_PRIMARY} !important;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_hero(title: str, subtitle: str) -> None:
    """Render the navy-and-cyan header banner."""
    st.markdown(
        f"""
        <div class="cm-hero">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(label: str, value: str | int) -> None:
    """Render a crisp KPI metric card matching the theme."""
    st.markdown(
        f"""
        <div class="cm-card">
            <div class="cm-card-title">{label}</div>
            <div class="cm-card-value">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def build_plotly_dependency_figure(graph: nx.DiGraph, title: str) -> go.Figure:
    """
    Convert a NetworkX DiGraph into an interactive Plotly figure with arrows,
    hover tooltips, and navy/cyan styling. Works completely offline.
    """
    fig = go.Figure()

    if graph.number_of_nodes() == 0:
        fig.add_annotation(
            text="No verified nodes found for this graph.",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(color=MUTED_TEXT, size=15),
        )
        fig.update_layout(
            title=dict(text=title, font=dict(color="#FFFFFF", size=16)),
            paper_bgcolor=NAVY_DARK,
            plot_bgcolor=NAVY_DARK,
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            height=420,
        )
        return fig

    # Deterministic layout so graphs don't jump randomly between reruns
    if graph.number_of_nodes() == 1:
        pos = {next(iter(graph.nodes())): (0.0, 0.0)}
    else:
        pos = nx.spring_layout(graph, seed=42, k=1.05 / max(1.0, graph.number_of_nodes() ** 0.35))

    # Draw edges with directional arrow annotations
    edge_x: list[float | None] = []
    edge_y: list[float | None] = []
    annotations = []

    for src, dst in graph.edges():
        x0, y0 = pos[src]
        x1, y1 = pos[dst]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])
        if src != dst:
            annotations.append(
                dict(
                    ax=x0,
                    ay=y0,
                    x=x1,
                    y=y1,
                    xref="x",
                    yref="y",
                    axref="x",
                    ayref="y",
                    showarrow=True,
                    arrowhead=3,
                    arrowsize=1.2,
                    arrowwidth=1.4,
                    arrowcolor="#38BDF8",
                    standoff=16,
                    startstandoff=12,
                    opacity=0.8,
                )
            )

    fig.add_trace(
        go.Scatter(
            x=edge_x,
            y=edge_y,
            line=dict(width=1.2, color="rgba(56, 189, 248, 0.35)"),
            hoverinfo="none",
            mode="lines",
        )
    )

    # Draw nodes
    node_x = []
    node_y = []
    node_labels = []
    node_hover = []
    node_colors = []
    node_sizes = []

    for node, data in graph.nodes(data=True):
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        degree = graph.degree(node)
        short_label = node.split("/")[-1] if "/" in node and "::" not in node else data.get("name", node.split("::")[-1])
        node_labels.append(short_label)

        in_deg = graph.in_degree(node)
        out_deg = graph.out_degree(node)
        lang = data.get("language", "").upper()
        line_info = f"Lines {data['start_line']}-{data['end_line']}" if "start_line" in data else f"{data.get('lines', '?')} lines"
        node_hover.append(
            f"<b>{node}</b><br>Language: {lang}<br>{line_info}<br>"
            f"Incoming: {in_deg} | Outgoing: {out_deg}"
        )

        # Highlight headers/files in white-cyan and active functions in vivid cyan
        if data.get("node_type") == "file":
            node_colors.append("#FFFFFF" if node.endswith((".h", ".hpp")) else CYAN_PRIMARY)
        else:
            node_colors.append("#22D3EE" if out_deg > 0 else "#38BDF8")
        node_sizes.append(22 + min(degree * 4, 18))

    fig.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            text=node_labels,
            textposition="top center",
            textfont=dict(color="#FFFFFF", size=12),
            hovertext=node_hover,
            hoverinfo="text",
            marker=dict(
                color=node_colors,
                size=node_sizes,
                line=dict(color="#061326", width=2),
            ),
        )
    )

    fig.update_layout(
        title=dict(text=title, font=dict(color="#FFFFFF", size=16)),
        showlegend=False,
        hovermode="closest",
        paper_bgcolor="#08182E",
        plot_bgcolor="#08182E",
        annotations=annotations,
        margin=dict(b=20, l=20, r=20, t=50),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        height=390,
    )
    return fig
