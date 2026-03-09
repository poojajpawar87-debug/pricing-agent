import streamlit as st
import uuid
import json
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from agents.pricing_agent import PricingAgent
from models.state import RunConfig, AgentState
from models.database import init_db, get_all_runs

# ─── PAGE CONFIG ────────────────────────────────────────────
st.set_page_config(
    page_title="PriceIQ — Pricing Recommendation Engine",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()

# ─── CUSTOM CSS ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@700;800&display=swap');

html, body, [class*="css"] { font-family: 'Space Mono', monospace; }

.stApp { background: #060a0e; color: #ddeeff; }

section[data-testid="stSidebar"] {
    background: #0a1018 !important;
    border-right: 1px solid #1a2d3d;
}
section[data-testid="stSidebar"] * { color: #ddeeff !important; }

.block-container { padding: 1.2rem 2rem; }

/* HEADER */
.big-header {
    text-align: center;
    padding: 20px 0 10px;
    border-bottom: 1px solid #1a2d3d;
    margin-bottom: 20px;
}
.big-header h1 {
    font-family: 'Syne', sans-serif;
    font-size: 2.2rem; font-weight: 800;
    color: #f5c842; letter-spacing: 4px; margin: 0;
}
.big-header p { color: #6a90b0; font-size: 0.75rem; letter-spacing: 2px; margin: 4px 0 0; }

/* STATE BADGE */
.state-badge {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 6px 16px; border-radius: 20px;
    font-size: 0.7rem; font-weight: 700; letter-spacing: 2px;
    border: 1px solid #1a2d3d; background: #0a1018;
}

/* CARDS */
.metric-card {
    background: #0f1923; border: 1px solid #1a2d3d;
    border-radius: 10px; padding: 16px; text-align: center;
    margin-bottom: 10px;
}
.metric-card .val {
    font-family: 'Syne', sans-serif;
    font-size: 2rem; font-weight: 800; line-height: 1;
}
.metric-card .lbl {
    font-size: 0.65rem; color: #6a90b0;
    text-transform: uppercase; letter-spacing: 1.5px; margin-top: 4px;
}

/* OPTIMAL PRICE BOX */
.optimal-box {
    background: linear-gradient(135deg, #1a1500, #0f1923);
    border: 2px solid #f5c842; border-radius: 12px;
    padding: 24px; text-align: center; margin: 10px 0;
}
.optimal-box .label { font-size: 0.7rem; color: #f5c842; letter-spacing: 3px; text-transform: uppercase; margin-bottom: 8px; }
.optimal-box .price { font-family: 'Syne', sans-serif; font-size: 3.5rem; font-weight: 800; color: #f5c842; line-height: 1; }
.optimal-box .sub { font-size: 0.7rem; color: #6a90b0; margin-top: 8px; }

/* STATE MACHINE */
.state-item {
    display: flex; align-items: center; gap: 10px;
    padding: 8px 12px; border-radius: 6px; margin-bottom: 4px;
    font-size: 0.75rem; font-weight: 700; letter-spacing: 1px;
    color: #2d4a60; border: 1px solid transparent;
}
.state-item.active { background: #1a1500; border-color: #f5c842; color: #f5c842; }
.state-item.done { background: #001a0d; color: #00e676; }

/* MESSAGE */
.msg-box {
    background: #0f1923; border: 1px solid #1a2d3d;
    border-radius: 8px; padding: 10px 14px;
    margin-bottom: 8px; font-size: 0.75rem;
}
.msg-box.agent { border-left: 3px solid #f5c842; }
.msg-box.system { border-left: 3px solid #00e676; }
.msg-role { font-size: 0.6rem; color: #6a90b0; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 3px; }

/* TOOL CALL */
.tool-box {
    background: #0a1018; border: 1px solid #1a2d3d;
    border-radius: 7px; padding: 10px 14px; margin-bottom: 6px;
    font-size: 0.72rem;
}
.tool-name { font-weight: 700; color: #f5c842; margin-bottom: 4px; }
.tool-ok { color: #00e676; font-size: 0.65rem; }
.tool-err { color: #ff5252; font-size: 0.65rem; }

/* BUTTONS */
div.stButton > button {
    background: #f5c842 !important; color: #060a0e !important;
    font-family: 'Space Mono', monospace !important;
    font-weight: 700 !important; border: none !important;
    border-radius: 6px !important; padding: 10px 20px !important;
    letter-spacing: 1px !important; font-size: 0.8rem !important;
    width: 100% !important;
}
div.stButton > button:hover { background: #ffd740 !important; box-shadow: 0 0 20px rgba(245,200,66,0.4) !important; }

div[data-testid="stNumberInput"] input,
div[data-testid="stTextInput"] input {
    background: #060a0e !important; color: #ddeeff !important;
    border: 1px solid #1a2d3d !important; border-radius: 6px !important;
    font-family: 'Space Mono', monospace !important;
}
div[data-testid="stSelectbox"] select {
    background: #060a0e !important; color: #ddeeff !important;
}

.stExpander { background: #0a1018 !important; border: 1px solid #1a2d3d !important; border-radius: 8px !important; }

hr { border-color: #1a2d3d !important; }
</style>
""", unsafe_allow_html=True)

# ─── HEADER ─────────────────────────────────────────────────
st.markdown("""
<div class="big-header">
    <h1>💰 PRICEIQ</h1>
    <p>AUTONOMOUS PRICING RECOMMENDATION ENGINE</p>
</div>
""", unsafe_allow_html=True)

# ─── SESSION STATE ───────────────────────────────────────────
if "result" not in st.session_state:
    st.session_state.result = None
if "running" not in st.session_state:
    st.session_state.running = False

# ─── SIDEBAR ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙ PRICING INPUTS")
    st.markdown("---")

    # Presets
    preset = st.selectbox("Quick Preset", ["Custom", "Smartphone", "Coffee Maker", "Running Shoes", "Headphones", "Laptop"])
    PRESETS = {
        "Smartphone":    {"name": "Smartphone",    "cost": 250, "price": 699, "comp": 649},
        "Coffee Maker":  {"name": "Coffee Maker",  "cost": 35,  "price": 89,  "comp": 79},
        "Running Shoes": {"name": "Running Shoes", "cost": 45,  "price": 120, "comp": 110},
        "Headphones":    {"name": "Headphones",    "cost": 80,  "price": 199, "comp": 179},
        "Laptop":        {"name": "Laptop",        "cost": 600, "price": 1299,"comp": 1199},
    }
    p = PRESETS.get(preset, {"name": "", "cost": 50, "price": 99, "comp": 89})

    product_name     = st.text_input("Product Name", value=p["name"], placeholder="e.g. Wireless Headphones")
    base_cost        = st.number_input("Base Cost ($)", min_value=1.0, value=float(p["cost"]), step=1.0)
    current_price    = st.number_input("Your Current Price ($)", min_value=1.0, value=float(p["price"]), step=1.0)
    competitor_price = st.number_input("Competitor Price ($)", min_value=1.0, value=float(p["comp"]), step=1.0)
    seed             = st.number_input("Seed (reproducibility)", min_value=1, value=42, step=1)

    st.markdown("---")

    run_btn   = st.button("▶ OPTIMIZE PRICE", disabled=st.session_state.running or not product_name.strip())
    reset_btn = st.button("↺ RESET", disabled=st.session_state.running)

    st.markdown("---")
    st.markdown("""
    <div style="font-size:0.65rem; color:#2d4a60; line-height:1.8;">
    💡 <b style="color:#6a90b0">How it works:</b><br>
    1. Analyzes your market position<br>
    2. Simulates demand at 30 price points<br>
    3. Calculates price elasticity<br>
    4. Finds optimal price for max revenue + profit<br>
    5. Generates recommendation report<br><br>
    Same seed = same results every time.
    </div>
    """, unsafe_allow_html=True)

    # Past Runs
    runs = get_all_runs()
    if runs:
        st.markdown("---")
        st.markdown("### 🕐 PAST RUNS")
        for r in runs[:5]:
            m = r.get("metrics", {})
            opt = m.get("optimal_price", 0) if isinstance(m, dict) else 0
            state_color = "#00e676" if r.get("final_state") == "DONE" else "#ff5252"
            st.markdown(f"""
            <div class="tool-box">
                <span style="color:#f5c842;font-weight:700">#{r['run_id']}</span>
                <span style="color:#6a90b0"> · {r['product_name']}</span><br>
                <span style="color:{state_color}">{r.get('final_state','?')}</span>
                <span style="color:#2d4a60"> · Optimal: ${opt:.2f}</span>
            </div>
            """, unsafe_allow_html=True)

# ─── RESET ───────────────────────────────────────────────────
if reset_btn:
    st.session_state.result = None
    st.session_state.running = False
    st.rerun()

# ─── MAIN LAYOUT ─────────────────────────────────────────────
col_left, col_center, col_right = st.columns([1.2, 2, 1.5])

result = st.session_state.result

# ── LEFT: State Machine + Transcript ──────────────────────────
with col_left:
    st.markdown("#### 🔄 STATE MACHINE")

    STATES = ["IDLE", "ANALYZING", "SIMULATING", "OPTIMIZING", "REPORTING", "DONE"]
    STATE_ICONS = {"IDLE":"○","ANALYZING":"◈","SIMULATING":"◎","OPTIMIZING":"◆","REPORTING":"◉","DONE":"●"}
    current_state = result.final_state if result else "IDLE"
    state_idx = STATES.index(current_state) if current_state in STATES else 0

    for i, s in enumerate(STATES):
        is_active = current_state == s
        is_done = state_idx > i
        cls = "active" if is_active else ("done" if is_done else "")
        icon = "✓" if is_done else STATE_ICONS.get(s, "○")
        st.markdown(f'<div class="state-item {cls}">{icon} &nbsp; {s}</div>', unsafe_allow_html=True)
        if i < len(STATES) - 1:
            st.markdown('<div style="width:1px;height:6px;background:#1a2d3d;margin-left:20px"></div>', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 💬 TRANSCRIPT")

    transcript_container = st.container()
    with transcript_container:
        if result and result.messages:
            for msg in result.messages:
                role_icon = "🤖" if msg.role == "agent" else "⚙"
                cls = msg.role
                st.markdown(f"""
                <div class="msg-box {cls}">
                    <div class="msg-role">{role_icon} {msg.role.upper()} · {msg.state or ''}</div>
                    {msg.content}
                </div>
                """, unsafe_allow_html=True)
        else:
            st.markdown('<div style="color:#2d4a60;font-size:0.75rem;padding:10px">Messages appear here during run...</div>', unsafe_allow_html=True)

# ── CENTER: Charts ─────────────────────────────────────────────
with col_center:
    # Status bar
    status_color = {"DONE": "#00e676", "ERROR": "#ff5252", "IDLE": "#2d4a60"}.get(current_state, "#f5c842")
    st.markdown(f"""
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;padding:10px 16px;background:#0a1018;border:1px solid #1a2d3d;border-radius:8px">
        <span style="font-family:Syne,sans-serif;font-size:1rem;font-weight:800;color:#f5c842">REVENUE vs PRICE CURVE</span>
        <span style="font-size:0.7rem;color:{status_color};font-weight:700">● {current_state}</span>
    </div>
    """, unsafe_allow_html=True)

    chart_placeholder = st.empty()
    demand_chart_placeholder = st.empty()

    if result and result.curve_data:
        df = pd.DataFrame(result.curve_data)
        opt_price = result.metrics.optimal_price if result.metrics else None

        # Revenue chart
        fig1 = go.Figure()
        fig1.add_trace(go.Scatter(
            x=df["price"], y=df["revenue"],
            mode="lines", fill="tozeroy",
            line=dict(color="#f5c842", width=2.5),
            fillcolor="rgba(245,200,66,0.1)",
            name="Revenue",
            hovertemplate="Price: $%{x:.2f}<br>Revenue: $%{y:,.0f}<extra></extra>",
        ))
        if opt_price:
            fig1.add_vline(x=opt_price, line_dash="dash", line_color="#f5c842", line_width=1.5,
                          annotation_text=f"OPTIMAL ${opt_price:.2f}", annotation_font_color="#f5c842",
                          annotation_font_size=10)
        fig1.update_layout(
            paper_bgcolor="#060a0e", plot_bgcolor="#060a0e",
            margin=dict(l=10,r=10,t=10,b=30), height=200,
            font=dict(family="Space Mono", color="#6a90b0", size=10),
            xaxis=dict(title="Price ($)", gridcolor="#1a2d3d", tickformat="$,.0f"),
            yaxis=dict(title="Revenue ($)", gridcolor="#1a2d3d", tickformat="$,.0f"),
            showlegend=False,
        )
        chart_placeholder.plotly_chart(fig1, use_container_width=True)

        # Demand chart
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=df["price"], y=df["demand_units"],
            mode="lines", fill="tozeroy",
            line=dict(color="#b388ff", width=2.5),
            fillcolor="rgba(179,136,255,0.1)",
            name="Demand",
            hovertemplate="Price: $%{x:.2f}<br>Demand: %{y:.0f} units<extra></extra>",
        ))
        if opt_price:
            fig2.add_vline(x=opt_price, line_dash="dash", line_color="#f5c842", line_width=1.5)
        fig2.update_layout(
            paper_bgcolor="#060a0e", plot_bgcolor="#060a0e",
            margin=dict(l=10,r=10,t=10,b=30), height=160,
            font=dict(family="Space Mono", color="#6a90b0", size=10),
            xaxis=dict(title="Price ($)", gridcolor="#1a2d3d", tickformat="$,.0f"),
            yaxis=dict(title="Demand (units)", gridcolor="#1a2d3d"),
            showlegend=False,
        )
        demand_chart_placeholder.plotly_chart(fig2, use_container_width=True)
    else:
        chart_placeholder.markdown("""
        <div style="height:200px;display:flex;align-items:center;justify-content:center;background:#0a1018;border:1px solid #1a2d3d;border-radius:8px;color:#2d4a60;font-size:0.8rem">
            Revenue curve appears after simulation runs
        </div>
        """, unsafe_allow_html=True)

    # Tool Calls
    st.markdown("#### 🔧 TOOL CALLS")
    tools_container = st.container()
    with tools_container:
        if result and result.tool_calls:
            TOOL_COLORS = {"analyze_market":"#40c4ff","simulate_demand":"#b388ff","calculate_elasticity":"#f5c842","optimize_price":"#00e676","generate_report":"#00e676"}
            shown = [tc for tc in result.tool_calls if tc.tool_name != "simulate_demand"]
            sim_count = sum(1 for tc in result.tool_calls if tc.tool_name == "simulate_demand")
            for tc in shown:
                color = TOOL_COLORS.get(tc.tool_name, "#6a90b0")
                status = "✓ OK" if tc.success else "✗ ERR"
                status_color = "#00e676" if tc.success else "#ff5252"
                with st.expander(f"{'📊' if 'market' in tc.tool_name else '⚡' if 'elast' in tc.tool_name else '🎯' if 'optim' in tc.tool_name else '📄'} {tc.tool_name} — {status} ({tc.duration_ms}ms)"):
                    col_a, col_b = st.columns(2)
                    with col_a:
                        st.markdown("**INPUT**")
                        st.json(tc.input)
                    with col_b:
                        st.markdown("**OUTPUT**")
                        if tc.output:
                            st.json(tc.output)
            if sim_count > 0:
                st.markdown(f'<div class="tool-box"><span class="tool-name">📈 simulate_demand</span><br><span class="tool-ok">✓ {sim_count} simulations completed successfully</span></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div style="color:#2d4a60;font-size:0.75rem;padding:10px">Tool calls appear here during run...</div>', unsafe_allow_html=True)

# ── RIGHT: Metrics + Report ────────────────────────────────────
with col_right:
    # Optimal price box
    if result and result.optimization:
        opt = result.optimization
        st.markdown(f"""
        <div class="optimal-box">
            <div class="label">✦ Optimal Price</div>
            <div class="price">${opt.get('optimal_price',0):.2f}</div>
            <div class="sub">
                Revenue: ${opt.get('expected_revenue',0):,.0f}<br>
                Profit: ${opt.get('expected_profit',0):,.0f}<br>
                Margin: {opt.get('margin_percent',0):.1f}%
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Metrics grid
    st.markdown("#### 📊 METRICS")
    if result and result.metrics:
        m = result.metrics
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(f'<div class="metric-card"><div class="val" style="color:#f5c842">{m.total_tool_calls}</div><div class="lbl">Tool Calls</div></div>', unsafe_allow_html=True)
            st.markdown(f'<div class="metric-card"><div class="val" style="color:#b388ff;font-size:1.4rem">{m.elasticity:.2f}</div><div class="lbl">Elasticity</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><div class="val" style="color:#40c4ff">{m.price_points_tested}</div><div class="lbl">Price Points</div></div>', unsafe_allow_html=True)
            st.markdown(f'<div class="metric-card"><div class="val" style="color:#00e676;font-size:1.4rem">{m.duration_seconds}s</div><div class="lbl">Duration</div></div>', unsafe_allow_html=True)

        # Transition history
        if result.transitions:
            with st.expander("🔄 State Transitions"):
                for t in result.transitions:
                    st.markdown(f'<span style="color:#6a90b0">{t.from_state}</span> <span style="color:#f5c842">→</span> <span style="color:#ddeeff;font-weight:700">{t.to_state}</span> <span style="color:#b388ff;font-size:0.65rem">({t.event})</span>', unsafe_allow_html=True)
    else:
        st.markdown('<div style="color:#2d4a60;font-size:0.75rem;padding:10px">Metrics appear after run completes...</div>', unsafe_allow_html=True)

    # Report
    st.markdown("#### 📄 REPORT")
    if result and result.report:
        st.download_button("⬇ Download Report", result.report, file_name=f"pricing_report_{result.run_id}.md", mime="text/markdown")
        with st.expander("View Full Report", expanded=True):
            st.markdown(result.report)
    else:
        st.markdown('<div style="color:#2d4a60;font-size:0.75rem;padding:10px">Report appears after analysis completes...</div>', unsafe_allow_html=True)

# ─── RUN AGENT ───────────────────────────────────────────────
if run_btn and product_name.strip():
    st.session_state.running = True
    run_id = str(uuid.uuid4())[:8].upper()
    config = RunConfig(
        run_id=run_id,
        product_name=product_name,
        base_cost=float(base_cost),
        current_price=float(current_price),
        competitor_price=float(competitor_price),
        seed=int(seed),
    )
    agent = PricingAgent(config)

    progress = st.progress(0, text="Starting analysis...")
    status_text = st.empty()

    STAGE_PROGRESS = {
        AgentState.ANALYZING: 20,
        AgentState.SIMULATING: 55,
        AgentState.OPTIMIZING: 80,
        AgentState.REPORTING: 95,
        AgentState.DONE: 100,
    }

    def on_update(result):
        pct = STAGE_PROGRESS.get(result.final_state if result.final_state == AgentState.DONE else agent.state, 10)
        progress.progress(pct, text=f"State: {agent.state}")
        st.session_state.result = result

    try:
        result = agent.run(on_update=on_update)
        st.session_state.result = result
        st.session_state.running = False
        progress.progress(100, text="✓ Complete!")
        st.rerun()
    except Exception as e:
        st.error(f"Error: {e}")
        st.session_state.running = False
