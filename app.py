"""
SentryOps — Streamlit Dashboard
"""
import os
import sys
import json
import time
import threading
import dotenv
import streamlit as st
import networkx as nx
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

dotenv.load_dotenv(override=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.outage_simulator import set_outage, set_healthy
from mcp_server.observability_server import read_services_data

st.set_page_config(
    page_title="SentryOps — Incident Response",
    page_icon="🛡️",
    layout="wide",
)

# ── Styling ────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    .stApp { background: #0d1117; color: #e6edf3; }
    .metric-card {
        background: #161b22; border: 1px solid #30363d;
        border-radius: 12px; padding: 18px 22px;
        text-align: center; margin-bottom: 10px;
    }
    .metric-card h3 { font-size: 1rem; color: #8b949e; margin: 0 0 6px; font-weight: 400; }
    .metric-card .val { font-size: 1.6rem; font-weight: 700; }
    .healthy { color: #3fb950; }
    .down { color: #f85149; }
    .section-header {
        font-size: 1.1rem; font-weight: 600; color: #c9d1d9;
        border-bottom: 1px solid #30363d; padding-bottom: 8px; margin-bottom: 16px;
    }
    .report-box {
        background: #161b22; border: 1px solid #30363d; border-radius: 10px;
        padding: 20px; font-family: monospace; font-size: 0.85rem;
        color: #c9d1d9; white-space: pre-wrap;
    }
</style>
""", unsafe_allow_html=True)

# ── Header ─────────────────────────────────────────────────────────────────────
col_logo, col_title = st.columns([1, 8])
with col_logo:
    st.markdown("## 🛡️")
with col_title:
    st.markdown("## SentryOps")
    st.caption("Multi-Agent Incident Response · Powered by Google ADK + Gemini")

st.divider()


# ── Load data ──────────────────────────────────────────────────────────────────
@st.cache_data(ttl=1)
def load_services():
    return read_services_data()["services"]


def refresh():
    st.cache_data.clear()


# ── Controls ───────────────────────────────────────────────────────────────────
ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([2, 2, 6])

with ctrl_col1:
    if st.button("🔴 Simulate Database Outage", use_container_width=True, type="primary"):
        set_outage()
        refresh()
        st.session_state["report"] = None
        st.rerun()

with ctrl_col2:
    if st.button("🟢 Restore Healthy State", use_container_width=True):
        set_healthy()
        refresh()
        st.session_state["report"] = None
        st.rerun()

st.divider()

# ── Service Status ─────────────────────────────────────────────────────────────
services = load_services()
st.markdown('<p class="section-header">📊 Service Health</p>', unsafe_allow_html=True)

cols = st.columns(len(services))
for col, (name, info) in zip(cols, services.items()):
    status = info["status"]
    error_rate = info["error_rate"]
    color = "healthy" if status == "healthy" else "down"
    icon = "✅" if status == "healthy" else "🔴"
    with col:
        st.markdown(f"""
        <div class="metric-card">
            <h3>{icon} {name}</h3>
            <div class="val {color}">{status.upper()}</div>
            <div style="color:#8b949e;font-size:0.8rem;margin-top:4px">
                Error rate: {error_rate:.1%}
            </div>
        </div>
        """, unsafe_allow_html=True)

st.divider()

# ── Dependency Graph ───────────────────────────────────────────────────────────
st.markdown('<p class="section-header">🕸️ Dependency Graph</p>', unsafe_allow_html=True)

G = nx.DiGraph()
for name, info in services.items():
    G.add_node(name, status=info["status"])
    for dep in info.get("dependencies", []):
        G.add_edge(name, dep)

node_colors = ["#3fb950" if services[n]["status"] == "healthy" else "#f85149" for n in G.nodes()]
fig, ax = plt.subplots(figsize=(10, 4))
fig.patch.set_facecolor("#161b22")
ax.set_facecolor("#161b22")

pos = nx.spring_layout(G, seed=42, k=2)
nx.draw_networkx(
    G, pos=pos, ax=ax,  # type: ignore
    node_color=node_colors, node_size=2000,
    font_color="white", font_size=9, font_weight="bold",
    edge_color="#8b949e", arrows=True,
    arrowstyle="-|>", arrowsize=18,
    connectionstyle="arc3,rad=0.1",
)
legend_patches = [
    mpatches.Patch(color="#3fb950", label="Healthy"),
    mpatches.Patch(color="#f85149", label="Down"),
]
ax.legend(handles=legend_patches, loc="upper right", facecolor="#161b22", labelcolor="white")
ax.axis("off")
st.pyplot(fig)
plt.close(fig)

st.divider()

# ── Agent Pipeline ─────────────────────────────────────────────────────────────
st.markdown('<p class="section-header">🤖 Agent Analysis</p>', unsafe_allow_html=True)

if "report" not in st.session_state:
    st.session_state["report"] = None


if st.button("🚀 Run Agent Pipeline", use_container_width=True, type="primary"):
    st.session_state["report"] = None
    with st.spinner("Agents are thinking... (Detection → RCA → Recommendation)"):
        try:
            from main import run_pipeline
            result = run_pipeline(trigger_service="frontend")
            st.session_state["report"] = result
        except Exception as e:
            st.session_state["report"] = {"error": str(e)}


if st.session_state["report"]:
    report = st.session_state["report"]

    if "error" in report:
        st.error(f"Pipeline failed: {report['error']}")
    else:
        tab1, tab2, tab3 = st.tabs(["🔍 Detection", "🔬 Root Cause", "📋 Incident Report"])

        with tab1:
            st.text(report.get("detection", "No output"))

        with tab2:
            st.text(report.get("rca", "No output"))

        with tab3:
            incident = report.get("incident_report", {})
            if incident:
                if "raw_response" in incident:
                    st.markdown(incident["raw_response"])
                else:
                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.metric("Severity", incident.get("severity", "—"))
                        st.metric("Root Cause", incident.get("root_cause", "—"))
                    with col_b:
                        affected = ", ".join(incident.get("affected_services", []))
                        st.metric("Affected Services", affected or "—")
                        st.metric("Timestamp", incident.get("timestamp", "—")[:19])
                    st.markdown("**📌 Propagation Chain**")
                    st.code(incident.get("propagation_chain", "—"))
                    st.markdown("**🔧 Recommended Fix**")
                    st.markdown(incident.get("fix", "No fix provided"))
            else:
                st.info("No incident report generated.")
