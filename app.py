import streamlit as st
import pandas as pd
from datetime import datetime

from src.incident_engine import simulate_incident, detect_incident
from src.investigator import investigate_incident


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="NexTrace Console | Incident Investigation",
    page_icon="🔍",
    layout="wide"
)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "history" not in st.session_state:
    st.session_state.history = []

if "latest_incident" not in st.session_state:
    st.session_state.latest_incident = None

if "remediation_status" not in st.session_state:
    st.session_state.remediation_status = None  # None | "approved" | "rejected"


def clear_previous_result():
    st.session_state.latest_incident = None
    st.session_state.remediation_status = None


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown(
    '<style>'
    '.block-container { padding-top: 1.8rem; padding-bottom: 3rem; max-width: 1500px; }'
    'html, body, [data-testid="stAppViewContainer"], [data-testid="stMarkdownContainer"], '
    '[data-testid="stMarkdownContainer"] * { font-family: Inter, "Segoe UI", sans-serif !important; }'
    '[data-testid="stMarkdownContainer"] h1 { font-size: 1.8rem !important; font-weight: 700 !important; }'
    '[data-testid="stMarkdownContainer"] h2 { font-size: 1.5rem !important; font-weight: 700 !important; }'
    '[data-testid="stMarkdownContainer"] h3 { font-size: 1.2rem !important; font-weight: 650 !important; }'
    '[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { font-size: 0.98rem !important; line-height: 1.65 !important; }'
    '[data-testid="stMetric"] { background: #171D29; border: 1px solid #293449; padding: 16px; border-radius: 12px; }'
    '.header-box { background: linear-gradient(110deg, #17243A, #202B43); padding: 25px; border-radius: 15px; border: 1px solid #34445F; margin-bottom: 22px; }'
    '.header-title { font-size: 32px; font-weight: 750; color: #FFFFFF; }'
    '.header-subtitle { color: #AAB8CC; font-size: 15px; margin-top: 4px; }'
    '.service-card { background: #171D29; border: 1px solid #293449; border-radius: 12px; padding: 16px 12px; text-align: center; min-height: 90px; margin-bottom: 12px; }'
    '.service-name { font-size: 15px; font-weight: 600; }'
    '.service-status { font-size: 13px; margin-top: 9px; font-weight: 600; }'
    '</style>',
    unsafe_allow_html=True
)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown(
    '<div class="header-box">'
    '<div class="header-title">🔍 NexTrace AI</div>'
    '<div class="header-subtitle">AI-Powered Microservice Incident Investigation Platform</div>'
    '<br>'
    '<span style="color:#4ADE80;">● Dashboard Available</span>'
    '&nbsp;&nbsp;&nbsp;'
    '<span style="color:#60A5FA;">● NVIDIA Nemotron AI</span>'
    '&nbsp;&nbsp;&nbsp;'
    '<span style="color:#A78BFA;">● Rule-Based Detection</span>'
    '</div>',
    unsafe_allow_html=True
)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("NexTrace Controls")
st.sidebar.subheader("Investigation")

scenario = st.sidebar.selectbox(
    "Select Incident Scenario",
    [
        "normal",
        "database_failure",
        "high_cpu",
        "faulty_deployment"
    ],
    key="scenario_select",
    on_change=clear_previous_result
)

run_investigation = st.sidebar.button(
    "🚀 Run Investigation",
    type="primary",
    use_container_width=True
)

st.sidebar.divider()
st.sidebar.subheader("About NexTrace")
st.sidebar.caption(
    "NexTrace analyses simulated system logs and metrics, "
    "then uses AI to generate an evidence-based incident report."
)
st.sidebar.caption("Environment: Simulated microservices")


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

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


# --------------------------------------------------
# PLATFORM OVERVIEW
# --------------------------------------------------

st.subheader("Platform Overview")

total_investigations = len(st.session_state.history)

overview_cols = st.columns(4)
overview_cols[0].metric("Platform Status", "Online")
overview_cols[1].metric("Available Scenarios", "4")
overview_cols[2].metric("AI Engine", "Nemotron")
overview_cols[3].metric("Session Investigations", total_investigations)


# --------------------------------------------------
# RUN INVESTIGATION
# --------------------------------------------------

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


# --------------------------------------------------
# DISPLAY LATEST INVESTIGATION
# --------------------------------------------------

result = st.session_state.latest_incident

if result:
    is_remediated = st.session_state.remediation_status == "approved"

    st.divider()
    st.subheader("Incident Overview")

    incident_cols = st.columns(3)
    incident_cols[0].metric("Selected Scenario", result["scenario"])
    incident_cols[1].metric("Detected Incident", result["detected"])
    incident_cols[2].metric(
        "Severity",
        "Resolved" if is_remediated else result["severity"]
    )

    if is_remediated:
        st.success("✅ Human-approved remediation executed. All microservices have recovered to Healthy.")
    elif result["scenario"] == "normal" and result["detected"] == "normal":
        st.success("No abnormal activity detected in this scenario.")
    elif result["detected"] == result["scenario"]:
        st.warning(f"Incident detected: {result['detected']}")
    else:
        st.error(
            f"Detection mismatch: expected {result['scenario']}, "
            f"but detected {result['detected']}."
        )

    # --------------------------------------------------
    # PERFORMANCE METRICS
    # --------------------------------------------------

    st.divider()
    st.subheader("System Performance Metrics")

    metrics = result["metrics"]
    metric_cols = st.columns(4)

    metric_cols[0].metric(
        "CPU Usage",
        f"{18 if is_remediated else metrics.get('cpu_usage', 0)}%"
    )
    metric_cols[1].metric(
        "Response Time",
        f"{85 if is_remediated else metrics.get('response_time', 0)} ms"
    )
    metric_cols[2].metric(
        "Database Connections",
        24 if is_remediated else metrics.get("database_connections", 0)
    )
    metric_cols[3].metric(
        "Error Rate",
        f"{0.0 if is_remediated else metrics.get('error_rate', 0)}%"
    )

    # --------------------------------------------------
    # MICROSERVICE HEALTH
    # --------------------------------------------------

    st.divider()
    st.subheader("Microservice Health")
    st.caption("Scenario-based service status for this simulated environment.")

    service_status = get_service_status(result["scenario"], remediated=is_remediated)
    service_columns = st.columns(3)

    for index, (service, status) in enumerate(service_status.items()):
        color = get_status_color(status)
        with service_columns[index % 3]:
            st.markdown(
                f'<div class="service-card">'
                f'<div class="service-name">{service}</div>'
                f'<div class="service-status" style="color:{color};">● {status}</div>'
                f'</div>',
                unsafe_allow_html=True
            )

    # --------------------------------------------------
    # SERVICE DEPENDENCY MAP
    # --------------------------------------------------

    st.divider()
    st.subheader("Service Dependency Map")
    st.caption("Logical dependencies represented by the NexTrace simulation.")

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

    # --------------------------------------------------
    # INCIDENT LOGS
    # --------------------------------------------------

    st.divider()
    st.subheader("Incident Logs")

    if not result["logs"]:
        st.caption("No logs emitted for this scenario.")
    else:
        for log in result["logs"]:
            upper_log = log.upper()
            if "ERROR" in upper_log or "CRITICAL" in upper_log:
                st.error(log)
            elif "WARNING" in upper_log or "WARN" in upper_log:
                st.warning(log)
            else:
                st.info(log)

    # --------------------------------------------------
    # AI INVESTIGATION REPORT
    # --------------------------------------------------

    st.divider()
    st.subheader("NexTrace AI Investigation")
    st.caption("Evidence-based incident analysis generated by NVIDIA Nemotron.")

    with st.container(border=True):
        st.markdown(result["report"])

    # --------------------------------------------------
    # HUMAN-IN-THE-LOOP REMEDIATION GATE
    # --------------------------------------------------

    if result["scenario"] != "normal":
        st.divider()
        st.subheader("Human-in-the-Loop Remediation Control")
        st.caption("AI proposes a remediation action, while human operators retain final execution approval.")

        plan = get_recommended_remediation(result["scenario"])

        with st.container(border=True):
            st.markdown(f"**Proposed Action:** {plan['action']}")
            st.code(plan["command"], language="bash")
            st.markdown(f"**Blast Radius / Risk:** `{plan['risk']}` — {plan['impact']}")

            btn_cols = st.columns([1, 1, 2])
            if btn_cols[0].button(
                "✅ Approve & Execute Fix",
                type="primary",
                disabled=is_remediated,
                use_container_width=True
            ):
                st.session_state.remediation_status = "approved"
                st.rerun()

            if btn_cols[1].button(
                "✖ Reject Plan",
                disabled=is_remediated,
                use_container_width=True
            ):
                st.session_state.remediation_status = "rejected"
                st.warning("Remediation rejected by operator. Manual intervention required.")

    # --------------------------------------------------
    # DOWNLOAD REPORT
    # --------------------------------------------------

    st.divider()
    st.download_button(
        label="📥 Download Investigation Report",
        data=result["report"],
        file_name=f"{result['scenario']}_investigation.txt",
        mime="text/plain",
        use_container_width=True
    )

else:
    st.info(
        "Select an incident scenario in the sidebar "
        "and click 'Run Investigation' to begin."
    )


# --------------------------------------------------
# INVESTIGATION HISTORY
# --------------------------------------------------

st.divider()
st.subheader("Investigation History")

if st.session_state.history:
    history_df = pd.DataFrame(st.session_state.history)
    st.dataframe(history_df, use_container_width=True, hide_index=True)
else:
    st.caption("No investigations recorded in this session yet.")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()
st.caption("NexTrace AI | CODERED'26 | AI Incident Investigation Prototype")