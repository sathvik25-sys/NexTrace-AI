import inspect
import re
from datetime import datetime
from html import escape
from pathlib import Path

import pandas as pd
import streamlit as st

from src.incident_engine import (
    SERVICES,
    SERVICE_DEPENDENCIES,
    assess_service_health,
    detect_incident,
    simulate_incident,
)
from src.investigator import MODEL, investigate

REPORT_DIR = Path(__file__).parent / "reports"

st.set_page_config(page_title="NexTrace AI | Command Center", page_icon="◈", layout="wide")


def _st_version():
    try:
        return tuple(int(p) for p in st.__version__.split(".")[:2])
    except ValueError:
        return (0, 0)


def full_width(fn):
    """Full-width kwargs that work across Streamlit versions.

    Newer Streamlit replaced use_container_width=True with width="stretch".
    """
    params = inspect.signature(fn).parameters
    if _st_version() >= (1, 50) and "width" in params:
        return {"width": "stretch"}
    if "use_container_width" in params:
        return {"use_container_width": True}
    return {}


BTN = full_width(st.button)
DL = full_width(st.download_button)
DF = full_width(st.dataframe)
GV = full_width(st.graphviz_chart)

for key, default in {"history": [], "latest_incident": None, "remediation_status": None}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def clear_previous_result():
    st.session_state.latest_incident = None
    st.session_state.remediation_status = None


st.markdown("""<style>
:root {color-scheme:dark;}
.stApp {background: radial-gradient(ellipse at 85% 0%, #14223d 0%, #090e19 43%); color:#e5edf8;}
[data-testid="stHeader"] {background:transparent;}
[data-testid="stSidebar"] {background:#0d1422; border-right:1px solid #263449;}
[data-testid="stSidebar"] * {color:#dce7f5;}
.block-container {max-width:1440px;padding-top:3rem;padding-bottom:2rem;}
[data-testid="stMarkdownContainer"] {color:#dce7f5; font-family:Inter,Segoe UI,sans-serif;}
[data-testid="stMarkdownContainer"] h1,[data-testid="stMarkdownContainer"] h2,[data-testid="stMarkdownContainer"] h3 {color:#f1f5ff;letter-spacing:-.035em;}
[data-testid="stCaptionContainer"] p {color:#9aacc5;}
[data-testid="stMetric"] {background:#111b2b;border:1px solid #26374e;border-radius:14px;padding:18px;min-height:105px;}
[data-testid="stMetricLabel"], [data-testid="stMetricValue"] {color:#e5edf8;}
[data-testid="stMetricValue"] {font-size:1.65rem;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:#26374e;}
.stButton button,.stDownloadButton button {border-radius:9px;border:1px solid #344760;background:#16243a;color:#e5edf8;transition:all .18s;}
.stButton button:hover,.stDownloadButton button:hover {border-color:#22d3ee;color:#67e8f9;}
.stButton button[kind="primary"] {background:#22d3ee;color:#071421;border:0;font-weight:700;}
.stButton button:disabled {opacity:.45;}
[data-baseweb="select"] > div,[data-baseweb="input"] {background:#111b2b;color:#e5edf8;border-color:#344760;}
[data-baseweb="tab-list"] {gap:12px;border-bottom:1px solid #26374e;}
[data-baseweb="tab"] {color:#a7b8d0;}
[data-baseweb="tab"][aria-selected="true"] {color:#67e8f9;}
.hero {padding:30px 32px;border:1px solid #30435f;border-radius:20px;background:linear-gradient(115deg,#101d30,#182344 75%,#252047);margin-bottom:20px;}
.eyebrow {font-size:11px;letter-spacing:.18em;font-weight:700;color:#67e8f9;}
.hero h1 {font-size:clamp(27px,4vw,43px);margin:10px 0;color:#f4f7ff;line-height:1.1;}
.hero p {color:#a8bad2;margin:10px 0 20px;}
.badge {display:inline-block;border:1px solid #38516a;border-radius:30px;padding:6px 11px;font-size:11px;color:#bdeaf4;margin:3px 6px 3px 0;}
.brand {font-size:25px;font-weight:800;letter-spacing:-1px;color:#f3f7ff;}
.brand b {color:#22d3ee;}
.service-card {background:#111b2b;border:1px solid #26374e;border-radius:12px;padding:18px;margin-bottom:10px;transition:transform .18s;}
.service-card:hover {transform:translateY(-2px);border-color:#54708f;}
.service-name {font-size:15px;font-weight:650;color:#e5edf8;}
.service-status {font-size:12px;margin-top:12px;font-weight:600;}
.terminal {background:#080e18;border:1px solid #26374e;border-radius:12px;padding:14px;max-height:430px;overflow:auto;}
.logline {font:12px/1.7 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;padding:7px;border-bottom:1px solid #182438;}
.empty {border:1px dashed #38516a;border-radius:16px;padding:35px;background:#101a2a;color:#b8c9df;}
</style>""", unsafe_allow_html=True)

labels = {
    "normal": "Normal operation",
    "database_failure": "Database failure",
    "high_cpu": "High CPU usage",
    "faulty_deployment": "Faulty deployment",
}
detection_labels = {**labels, "unknown_incident": "Unclassified anomaly"}

with st.sidebar:
    st.markdown('<div class="brand"><b>◈</b> NexTrace AI</div><div class="eyebrow">INCIDENT INTELLIGENCE</div>', unsafe_allow_html=True)
    st.divider()
    st.caption("WORKSPACE / SIMULATION")
    scenario = st.selectbox("Incident scenario", list(labels), format_func=labels.get, key="scenario_select", on_change=clear_previous_result)
    run_investigation = st.button("▶ Run investigation", type="primary", **BTN)
    st.divider()
    st.caption("ENGINE")
    st.markdown(f"**{MODEL}**  \nRule-based detection + LLM investigation")
    st.info("Sandbox environment · No live infrastructure commands are executed.")
    st.caption("CODERED’26 / NexTrace prototype")

st.markdown('<div class="hero"><div class="eyebrow">NEXTRACE / OPERATIONS WORKSPACE</div><h1>Incident Command Center</h1><p>Detect anomalies. Investigate root causes. Review recovery actions.</p><span class="badge">● Simulation environment</span><span class="badge">✦ Nemotron AI</span><span class="badge">Human approval required</span></div>', unsafe_allow_html=True)


def get_severity(detected: str) -> str:
    return {
        "normal": "None",
        "database_failure": "Critical",
        "high_cpu": "High",
        "faulty_deployment": "High",
        "unknown_incident": "Unknown",
    }.get(detected, "Unknown")


# Illustrative playbooks. Nothing here is executed, and none of the values
# (replica counts, versions, timings) come from the incident evidence.
REMEDIATION = {
    "database_failure": {
        "action": "Restart the database and verify connectivity",
        "command": "kubectl rollout restart statefulset/postgres -n ecommerce",
        "risk": "Medium",
        "impact": "Expected: connections recover. Brief checkout interruption is possible during the restart.",
        "approvable": True,
    },
    "high_cpu": {
        "action": "Scale out the Product Service",
        "command": "kubectl scale deployment/product-service --replicas=4 -n ecommerce",
        "risk": "Low",
        "impact": "Expected: load is spread over more replicas. Replica count is an example; size it from capacity data.",
        "approvable": True,
    },
    "faulty_deployment": {
        "action": "Roll back the Payment Service to its previous revision",
        "command": "kubectl rollout undo deployment/payment-service -n ecommerce",
        "risk": "Low",
        "impact": "Expected: the previous configuration is restored. Confirm the previous revision is healthy first.",
        "approvable": True,
    },
    "unknown_incident": {
        "action": "Manual investigation required",
        "command": "kubectl get pods -n ecommerce",
        "risk": "Low",
        "impact": "The detector found an anomaly it cannot classify. No automated plan is proposed.",
        "approvable": False,
    },
}


def get_status_color(status: str) -> str:
    return {
        "Healthy": "#4ADE80",
        "Down": "#F87171",
        "Affected": "#F87171",
        "Degraded": "#FBBF24",
        "At Risk": "#FBBF24",
    }.get(status, "#AAB8CC")


def load_cached_report(scenario_name):
    for ext in (".md", ".txt"):
        path = REPORT_DIR / f"{scenario_name}_report{ext}"
        if path.exists():
            return path.read_text(encoding="utf-8")
    return None


if run_investigation:
    incident = simulate_incident(scenario)
    detected = detect_incident(incident)

    report, source, ai_category, truncated = None, "live", None, False
    try:
        with st.spinner(f"Analysing logs and metrics with {MODEL}..."):
            ai = investigate(incident)
        report, ai_category, truncated = ai["report"], ai["category"], ai["truncated"]
    except Exception as error:
        cached = load_cached_report(scenario)
        if cached is None:
            st.error(f"Investigation failed: {error}")
        else:
            report, source = cached, "cached"
            st.warning(
                f"AI service unavailable ({error}). Showing a previously saved report "
                "for this scenario; figures may differ from the current simulation."
            )

    if report is not None:
        st.session_state.remediation_status = None
        result = {
            "scenario": scenario,
            "detected": detected,
            "severity": get_severity(detected),
            "metrics": incident["metrics"],
            "service_metrics": incident["service_metrics"],
            "logs": incident["logs"],
            "report": report,
            "report_source": source,
            "ai_category": ai_category,
            "truncated": truncated,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        st.session_state.latest_incident = result
        st.session_state.history.insert(0, {
            "Time": result["timestamp"],
            "Scenario": labels[scenario],
            "Detected": detection_labels.get(detected, detected),
            "Severity": result["severity"],
            "Report": "Live AI" if source == "live" else "Cached",
        })
        if source == "live":
            st.success("Investigation completed successfully!")

result = st.session_state.latest_incident
status = st.session_state.remediation_status
is_remediated = status == "approved"

if result:
    incident_health = assess_service_health(result["service_metrics"])
    services = {name: "Healthy" for name in SERVICES} if is_remediated else incident_health
else:
    incident_health, services = {}, {}

cols = st.columns(4)
cols[0].metric("Workspace", "Ready")
cols[1].metric("Healthy services", f"{sum(v == 'Healthy' for v in services.values())}/{len(SERVICES)}" if result else "—")
cols[2].metric("Incident severity", ("Resolved (sim.)" if is_remediated else result["severity"]) if result else "—")
cols[3].metric("Investigations", len(st.session_state.history))

if result:
    st.download_button("⬇ Download investigation report", data=result["report"], file_name=f"{result['scenario']}_investigation.md", mime="text/markdown", key="main_report_download", **DL)

overview, topology, logs_tab, ai_tab, fix_tab, history_tab = st.tabs(["Overview", "Service topology", "Event logs", "AI investigation", "Remediation", "History"])

with overview:
    if not result:
        st.markdown('<div class="empty"><div class="eyebrow">01 / GET STARTED</div><h2>Ready for your first investigation</h2><p>Choose a scenario in the sidebar and run an investigation to unlock system metrics, service topology and AI analysis.</p></div>', unsafe_allow_html=True)
        st.subheader("Available simulations")
        for col, (name, label) in zip(st.columns(4), labels.items()):
            with col:
                st.markdown(f'<div class="service-card"><div class="service-name">{label}</div><div class="service-status" style="color:#67e8f9">{get_severity(name)} severity</div></div>', unsafe_allow_html=True)
    else:
        st.subheader(detection_labels.get(result["detected"], result["detected"]))
        st.caption(f"Investigation recorded at {result['timestamp']}")
        if is_remediated:
            st.success("Simulated recovery approved. Displayed recovery metrics are illustrative, not measured.")
        elif result["detected"] != result["scenario"]:
            st.error(f"Detector result ({result['detected']}) differs from the simulated scenario ({result['scenario']}).")
        elif result["detected"] == "normal":
            st.success("No abnormal activity detected.")
        elif result["detected"] == "unknown_incident":
            st.warning("Anomaly detected but not classified. Manual review required.")
        else:
            st.warning(f"Incident detected: {detection_labels[result['detected']]}")

        st.subheader("System telemetry")
        st.caption("Peak values across services at the time of the incident.")
        metrics = result["metrics"]
        tiles = [
            ("CPU usage (peak)", "cpu_usage", "%", 18),
            ("Response time (peak)", "response_time", " ms", 85),
            ("DB connections", "database_connections", "", 24),
            ("Error rate (peak)", "error_rate", "%", 0.0),
        ]
        for col, (label, key, unit, recovery) in zip(st.columns(4), tiles):
            value = recovery if is_remediated else metrics.get(key)
            col.metric(label, f"{value}{unit}" if value is not None else "—")

        st.subheader("Per-service telemetry")
        rows = []
        for name in SERVICES:
            m = result["service_metrics"].get(name, {})
            rows.append({
                "Service": name,
                "CPU %": m.get("cpu_usage_percent"),
                "Latency (ms)": m.get("response_time_ms"),
                "Error rate %": m.get("error_rate_percent"),
                "DB connections": m.get("active_connections"),
                "Status at incident": incident_health[name],
            })
        table = pd.DataFrame(rows)
        table["DB connections"] = table["DB connections"].astype("Int64")
        st.dataframe(table, hide_index=True, **DF)

        st.subheader("Performance charts")
        st.caption("Incident snapshot compared with the illustrative recovery target. These are not live time-series measurements.")
        chart_cols = st.columns(2)
        for i, (label, key, unit, target) in enumerate([
            ("CPU usage (peak)", "cpu_usage", "%", 18),
            ("Response time (peak)", "response_time", "ms", 85),
            ("Database connections", "database_connections", "connections", 24),
            ("Error rate (peak)", "error_rate", "%", 0.0),
        ]):
            with chart_cols[i % 2]:
                st.markdown(f"**{label} ({unit})**")
                observed = pd.to_numeric(metrics.get(key), errors="coerce")
                if pd.notna(observed):
                    comparison = pd.DataFrame(
                        {label: [observed, target]},
                        index=["Incident", "Simulated recovery" if is_remediated else "Recovery target"],
                    )
                    st.bar_chart(comparison, height=210)
                else:
                    st.caption("Metric unavailable for this incident.")

        st.subheader("Microservice health")
        st.caption("Derived from each service's own metrics and its dependencies · simulated environment")
        service_cols = st.columns(3)
        for i, (service, health) in enumerate(services.items()):
            with service_cols[i % 3]:
                st.markdown(f'<div class="service-card" style="border-left:3px solid {get_status_color(health)}"><div class="service-name">{service}</div><div class="service-status" style="color:{get_status_color(health)}">● {health}</div></div>', unsafe_allow_html=True)


def render_topology():
    st.subheader("Service dependency map")
    if not result:
        st.info("Run an investigation to view the topology.")
        return

    node_colors = {"Healthy": "#173D32", "Down": "#6B2028", "Affected": "#6B2028", "Degraded": "#654A16", "At Risk": "#654A16"}
    node_borders = {"Healthy": "#4ADE80", "Down": "#F87171", "Affected": "#F87171", "Degraded": "#FBBF24", "At Risk": "#FBBF24"}

    def node_id(service):
        return re.sub(r"\W+", "_", service).lower()

    nodes = []
    for service in SERVICES:
        health = services[service]
        fill = node_colors.get(health, "#293449")
        border = node_borders.get(health, "#AAB8CC")
        nodes.append(f'{node_id(service)} [label="{service}\\n[{health}]", fillcolor="{fill}", color="{border}"];')

    edges = [
        f"{node_id(service)} -> {node_id(dep)};"
        for service, deps in SERVICE_DEPENDENCIES.items()
        for dep in deps
    ]

    dot = (
        "digraph NexTrace {\n"
        '  graph [bgcolor="transparent", rankdir=LR, pad="0.35", nodesep="0.65", ranksep="0.9", splines=polyline];\n'
        '  node [shape=box, style="rounded,filled", fontname="Arial", fontsize=11, fontcolor="#F3F4F6", penwidth=2, margin="0.22,0.14"];\n'
        '  edge [color="#8291A8", penwidth=1.8, arrowsize=0.8];\n'
        + "\n".join(f"  {line}" for line in nodes + edges)
        + "\n}"
    )

    st.graphviz_chart(dot, **GV)
    st.caption("Arrows point from a service to the service it depends on. Authentication has no defined dependencies in this simulation.")

    legend_cols = st.columns(5)
    for column, (label, color) in zip(legend_cols, [("Healthy", "#4ADE80"), ("Degraded", "#FBBF24"), ("At Risk", "#FBBF24"), ("Affected", "#F87171"), ("Down", "#F87171")]):
        column.markdown(f'<span style="color:{color};">●</span> {label}', unsafe_allow_html=True)


with overview:
    if result:
        render_topology()
with topology:
    render_topology()

with logs_tab:
    st.subheader("Event stream")
    if not result or not result["logs"]:
        st.caption("No event logs available.")
    else:
        search = st.text_input("Search logs", placeholder="Filter by service, message or keyword")
        level = st.selectbox("Log level", ["All", "Error", "Warning", "Info"])
        rows = []
        for log in result["logs"]:
            log = str(log)
            upper = log.upper()
            kind = "Error" if "ERROR" in upper or "CRITICAL" in upper else "Warning" if "WARN" in upper else "Info"
            if (level == "All" or level == kind) and search.lower() in log.lower():
                color = {"Error": "#f87171", "Warning": "#fbbf24", "Info": "#93c5fd"}[kind]
                rows.append(f'<div class="logline" style="color:{color}">{escape(log)}</div>')
        st.caption(f"{len(rows)} matching events · original investigation snapshot")
        st.markdown('<div class="terminal">' + (''.join(rows) or 'No matching events.') + '</div>', unsafe_allow_html=True)

with ai_tab:
    st.subheader("✦ Nemotron investigation")
    if result:
        st.caption("AI-generated analysis of the original incident; verify recommendations before use.")
        if result["report_source"] == "cached":
            st.warning("Cached report: the AI service was unavailable, so this is a previously saved report.")
        else:
            agree = result["ai_category"] == result["detected"]
            st.caption(
                f"AI root-cause category: **{result['ai_category']}** · "
                f"rule-based detector: **{result['detected']}** · "
                + ("✔ agree" if agree else "✖ disagree, review manually")
            )
        if result["truncated"]:
            st.warning("The model's report was cut off by the token limit. Re-run, or raise max_tokens in src/investigator.py.")
        with st.container(border=True):
            st.markdown(result["report"])
        st.download_button("Download investigation report", data=result["report"], file_name=f"{result['scenario']}_investigation.md", mime="text/markdown", key="ai_report_download", **DL)
    else:
        st.info("Run an investigation to generate an AI report.")

with fix_tab:
    st.subheader("Human approval gate")
    st.caption("Illustrative remediation playbook · simulation only")
    if not result or result["detected"] == "normal":
        st.info("No remediation plan is required for the current workspace state.")
    else:
        plan = REMEDIATION[result["detected"]]
        with st.container(border=True):
            st.markdown(f"### {plan['action']}")
            st.markdown(f"**Estimated risk:** {plan['risk']}  \n**Expected impact:** {plan['impact']}")
            st.code(plan["command"], language="bash")
            st.warning("Reference command only. Approval updates the simulated state; it does not run Kubernetes commands.")
            if not plan["approvable"]:
                st.info("No automated recovery is proposed for an unclassified anomaly.")
            else:
                if status == "approved":
                    st.success("Approved · simulated recovery displayed.")
                elif status == "rejected":
                    st.error("Rejected by operator · manual review required.")
                a, b = st.columns(2)
                if a.button("Approve simulated recovery", type="primary", disabled=is_remediated, **BTN):
                    st.session_state.remediation_status = "approved"
                    st.rerun()
                if b.button("Reject plan", disabled=is_remediated or status == "rejected", **BTN):
                    st.session_state.remediation_status = "rejected"
                    st.rerun()

with history_tab:
    st.subheader("Investigation history")
    if st.session_state.history:
        df = pd.DataFrame(st.session_state.history)
        st.dataframe(df, hide_index=True, **DF)
        st.download_button("Export session history", df.to_csv(index=False), "nextrace_history.csv", "text/csv")
    else:
        st.caption("No investigations recorded in this session yet.")

st.caption("NexTrace · CODERED’26 prototype · all incidents are simulated")