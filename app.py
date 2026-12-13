import streamlit as st
import pandas as pd
from datetime import datetime
from html import escape
from src.incident_engine import simulate_incident, detect_incident
from src.investigator import investigate_incident

st.set_page_config(page_title="NexTrace AI | Command Center", page_icon="◈", layout="wide")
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

labels = {"normal":"Normal operation", "database_failure":"Database failure", "high_cpu":"High CPU usage", "faulty_deployment":"Faulty deployment"}
with st.sidebar:
    st.markdown('<div class="brand"><b>◈</b> NexTrace AI</div><div class="eyebrow">INCIDENT INTELLIGENCE</div>', unsafe_allow_html=True)
    st.divider()
    st.caption("WORKSPACE / SIMULATION")
    scenario = st.selectbox("Incident scenario", list(labels), format_func=labels.get, key="scenario_select", on_change=clear_previous_result)
    run_investigation = st.button("▶ Run investigation", type="primary", use_container_width=True)
    st.divider()
    st.caption("ENGINE")
    st.markdown("**NVIDIA Nemotron**  \nRule-based incident detection")
    st.info("Sandbox environment · No live infrastructure commands are executed.")
    st.caption("CODERED’26 / NexTrace prototype")

st.markdown('<div class="hero"><div class="eyebrow">NEXTRACE / OPERATIONS WORKSPACE</div><h1>Incident Command Center</h1><p>Detect anomalies. Investigate root causes. Review recovery actions.</p><span class="badge">● Simulation environment</span><span class="badge">✦ Nemotron AI</span><span class="badge">Human approval required</span></div>', unsafe_allow_html=True)

def get_severity(incident_scenario: str) -> str:
    severity_map = {
        "normal": "None",
        "database_failure": "Critical",
        "high_cpu": "High",
        "faulty_deployment": "High"
    }
    return severity_map.get(incident_scenario, "Unknown")


def get_recommended_remediation(incident_scenario: str) -> dict:
    plans = {
        "normal": {
            "action": "No action required",
            "command": "kubectl get pods -n ecommerce",
            "risk": "Low",
            "impact": "System operating within SLO thresholds."
        },
        "database_failure": {
            "action": "Restart Primary DB Connection Pool & Failover Replica",
            "command": "kubectl rollout restart statefulset/postgres-primary -n ecommerce",
            "risk": "Medium",
            "impact": "Restores DB pool; brief 3s read-only pause on checkout."
        },
        "high_cpu": {
            "action": "Horizontally Autoscale Product Service Replicas (2 → 5)",
            "command": "kubectl scale deployment/product-service --replicas=5 -n ecommerce",
            "risk": "Low",
            "impact": "Zero downtime; distributes incoming catalog traffic."
        },
        "faulty_deployment": {
            "action": "Rollback Payment Service to Last Stable Revision (v1.4.2)",
            "command": "kubectl rollout undo deployment/payment-service -n ecommerce",
            "risk": "Low",
            "impact": "Reverts broken payment gateway config immediately."
        }
    }
    return plans.get(incident_scenario, plans["normal"])


def get_service_status(incident_scenario: str, remediated: bool = False) -> dict:
    services = {
        "Authentication": "Healthy",
        "Product Service": "Healthy",
        "Cart Service": "Healthy",
        "Order Service": "Healthy",
        "Payment Service": "Healthy",
        "Database Service": "Healthy"
    }

    if remediated:
        return services

    if incident_scenario == "database_failure":
        services["Database Service"] = "Down"
        services["Payment Service"] = "Affected"
        services["Order Service"] = "Affected"
        services["Cart Service"] = "At Risk"
    elif incident_scenario == "high_cpu":
        services["Product Service"] = "Degraded"
        services["Cart Service"] = "At Risk"
    elif incident_scenario == "faulty_deployment":
        services["Payment Service"] = "Degraded"
        services["Order Service"] = "Affected"

    return services


def get_status_color(status: str) -> str:
    colors = {
        "Healthy": "#4ADE80",
        "Down": "#F87171",
        "Affected": "#F87171",
        "Degraded": "#FBBF24",
        "At Risk": "#FBBF24"
    }
    return colors.get(status, "#AAB8CC")



if run_investigation:
    try:
        with st.spinner("Analysing logs and metrics with NVIDIA Nemotron..."):
            incident = simulate_incident(scenario)
            detected = detect_incident(incident)
            report = investigate_incident(incident)

        st.session_state.remediation_status = None

        result = {
            "scenario": scenario,
            "detected": detected,
            "severity": get_severity(scenario),
            "metrics": incident.get("metrics", {}),
            "logs": incident.get("logs", []),
            "report": report,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }

        st.session_state.latest_incident = result
        st.session_state.history.insert(
            0,
            {
                "Time": result["timestamp"],
                "Scenario": scenario,
                "Detection": detected,
                "Severity": result["severity"]
            }
        )

        st.success("Investigation completed successfully!")

    except Exception as error:
        st.error(f"Investigation failed: {error}")




result = st.session_state.latest_incident
status = st.session_state.remediation_status
is_remediated = status == "approved"
services = get_service_status(result["scenario"], is_remediated) if result else {}
cols = st.columns(4)
cols[0].metric("Workspace", "Ready")
cols[1].metric("Healthy services", f"{sum(v == 'Healthy' for v in services.values())}/6" if result else "—")
cols[2].metric("Incident severity", ("Resolved (sim.)" if is_remediated else result["severity"]) if result else "—")
cols[3].metric("Investigations", len(st.session_state.history))

if result:
    st.download_button("⬇ Download investigation report", data=result["report"], file_name=f"{result['scenario']}_investigation.txt", mime="text/plain", key="main_report_download", use_container_width=True)

overview, topology, logs_tab, ai_tab, fix_tab, history_tab = st.tabs(["Overview", "Service topology", "Event logs", "AI investigation", "Remediation", "History"])
with overview:
    if not result:
        st.markdown('<div class="empty"><div class="eyebrow">01 / GET STARTED</div><h2>Ready for your first investigation</h2><p>Choose a scenario in the sidebar and run an investigation to unlock system metrics, service topology and AI analysis.</p></div>', unsafe_allow_html=True)
        st.subheader("Available simulations")
        for col, (name, label) in zip(st.columns(4), labels.items()):
            with col:
                st.markdown(f'<div class="service-card"><div class="service-name">{label}</div><div class="service-status" style="color:#67e8f9">{get_severity(name)} severity</div></div>', unsafe_allow_html=True)
    else:
        st.subheader(labels.get(result["scenario"], result["scenario"]))
        st.caption(f"Investigation recorded at {result['timestamp']}")
        if is_remediated:
            st.success("Simulated recovery approved. Displayed recovery metrics are illustrative, not measured.")
        elif result["detected"] != result["scenario"]:
            st.error(f"Detection mismatch: expected {result['scenario']}, detected {result['detected']}.")
        elif result["scenario"] == "normal":
            st.success("No abnormal activity detected.")
        else:
            st.warning(f"Incident detected: {result['detected']}")
        st.subheader("System telemetry")
        metrics = result["metrics"]
        for col, (label, key, unit, recovery) in zip(st.columns(4), [("CPU usage","cpu_usage","%",18),("Response time","response_time"," ms",85),("DB connections","database_connections","",24),("Error rate","error_rate","%",0.0)]):
            value = recovery if is_remediated else metrics.get(key)
            col.metric(label, f"{value}{unit}" if value is not None else "—")
        st.subheader("Performance charts")
        st.caption("Incident snapshot compared with the illustrative recovery target. These are not live time-series measurements.")
        chart_cols = st.columns(2)
        for i, (label, key, unit, target) in enumerate([
            ("CPU usage", "cpu_usage", "%", 18),
            ("Response time", "response_time", "ms", 85),
            ("Database connections", "database_connections", "connections", 24),
            ("Error rate", "error_rate", "%", 0.0),
        ]):
            with chart_cols[i % 2]:
                st.markdown(f"**{label} ({unit})**")
                observed = pd.to_numeric(metrics.get(key), errors="coerce")
                if pd.notna(observed):
                    comparison = pd.DataFrame({label: [observed, target]}, index=["Incident", "Simulated recovery" if is_remediated else "Recovery target"])
                    st.bar_chart(comparison, height=210)
                else:
                    st.caption("Metric unavailable for this incident.")
        st.subheader("Microservice health")
        st.caption("Scenario-based status · simulated environment")
        service_cols = st.columns(3)
        for i, (service, health) in enumerate(services.items()):
            with service_cols[i % 3]:
                st.markdown(f'<div class="service-card" style="border-left:3px solid {get_status_color(health)}"><div class="service-name">{service}</div><div class="service-status" style="color:{get_status_color(health)}">● {health}</div></div>', unsafe_allow_html=True)
def render_topology():
    st.subheader("Service dependency map")
    if not result:
        st.info("Run an investigation to view the topology.")
    else:
        service_status = services
        node_colors = {
            "Healthy": "#173D32",
            "Down": "#6B2028",
            "Affected": "#6B2028",
            "Degraded": "#654A16",
            "At Risk": "#654A16"
        }

        node_borders = {
            "Healthy": "#4ADE80",
            "Down": "#F87171",
            "Affected": "#F87171",
            "Degraded": "#FBBF24",
            "At Risk": "#FBBF24"
        }

        def graph_node(service: str, node_id: str) -> str:
            status = service_status[service]
            fill = node_colors.get(status, "#293449")
            border = node_borders.get(status, "#AAB8CC")
            label = f"{service}\\n[{status}]"
            return f'{node_id} [label="{label}", fillcolor="{fill}", color="{border}"];'

        dot = f"""
        digraph NexTrace {{
            graph [
                bgcolor="transparent",
                rankdir=LR,
                pad="0.35",
                nodesep="0.65",
                ranksep="0.9",
                splines=polyline
            ];
            node [
                shape=box,
                style="rounded,filled",
                fontname="Arial",
                fontsize=11,
                fontcolor="#F3F4F6",
                penwidth=2,
                margin="0.22,0.14"
            ];
            edge [
                color="#8291A8",
                penwidth=1.8,
                arrowsize=0.8
            ];

            {graph_node("Authentication", "auth")}
            {graph_node("Product Service", "product")}
            {graph_node("Cart Service", "cart")}
            {graph_node("Order Service", "orders")}
            {graph_node("Payment Service", "payment")}
            {graph_node("Database Service", "database")}

            cart -> product;
            cart -> database;
            orders -> payment;
            orders -> database;
            payment -> database;

            {{ rank=same; auth; product; }}
        }}
        """

        st.graphviz_chart(dot, use_container_width=True)

        st.caption(
            "Arrows represent logical service dependencies. "
            "Authentication is shown separately because no dependency "
            "for it is defined in the current simulation."
        )

        legend_cols = st.columns(5)
        legend_items = [
            ("Healthy", "#4ADE80"),
            ("Degraded", "#FBBF24"),
            ("At Risk", "#FBBF24"),
            ("Affected", "#F87171"),
            ("Down", "#F87171")
        ]
        for column, (label, color) in zip(legend_cols, legend_items):
            column.markdown(
                f'<span style="color:{color};">●</span> {label}',
                unsafe_allow_html=True
            )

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
                color = {"Error":"#f87171", "Warning":"#fbbf24", "Info":"#93c5fd"}[kind]
                rows.append(f'<div class="logline" style="color:{color}">{escape(log)}</div>')
        st.caption(f"{len(rows)} matching events · original investigation snapshot")
        st.markdown('<div class="terminal">'+(''.join(rows) or 'No matching events.')+'</div>', unsafe_allow_html=True)
with ai_tab:
    st.subheader("✦ Nemotron investigation")
    if result:
        st.caption("AI-generated analysis of the original incident; verify recommendations before use.")
        with st.container(border=True):
            st.markdown(result["report"])
        st.download_button("Download investigation report", data=result["report"], file_name=f"{result['scenario']}_investigation.txt", mime="text/plain", key="ai_report_download", use_container_width=True)
    else:
        st.info("Run an investigation to generate an AI report.")
with fix_tab:
    st.subheader("Human approval gate")
    st.caption("Scenario-based remediation proposal · simulation only")
    if not result or result["scenario"] == "normal":
        st.info("No remediation plan is required for the current workspace state.")
    else:
        plan = get_recommended_remediation(result["scenario"])
        with st.container(border=True):
            st.markdown(f"### {plan['action']}")
            st.markdown(f"**Estimated risk:** {plan['risk']}  \n**Expected impact:** {plan['impact']}")
            st.code(plan["command"], language="bash")
            st.warning("Reference command only. Approval updates simulated state; it does not run Kubernetes commands.")
            if status == "approved":
                st.success("Approved · simulated recovery displayed.")
            elif status == "rejected":
                st.error("Rejected by operator · manual review required.")
            a,b = st.columns(2)
            if a.button("Approve simulated recovery", type="primary", disabled=is_remediated, use_container_width=True):
                st.session_state.remediation_status = "approved"
                st.rerun()
            if b.button("Reject plan", disabled=is_remediated or status == "rejected", use_container_width=True):
                st.session_state.remediation_status = "rejected"
                st.rerun()
with history_tab:
    st.subheader("Investigation history")
    if st.session_state.history:
        df = pd.DataFrame(st.session_state.history)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("Export session history", df.to_csv(index=False), "nextrace_history.csv", "text/csv")
    else:
        st.caption("No investigations recorded in this session yet.")
st.divider()
