NexTrace AI
AI-Powered Microservice Incident Investigation Platform

Don't just detect failures. Discover why they happen.

Overview

NexTrace is an AI-powered incident investigation platform designed to identify probable root causes of failures in interconnected cloud-native applications.

Modern applications depend on multiple services working together. A failure in one service can affect other services, resulting in failed transactions, increased latency and application downtime.

NexTrace aims to simplify incident investigation by analysing application logs, performance metrics and service dependencies to identify probable root causes and recommend corrective actions.

Problem Statement

Identifying the root cause of incidents in microservice-based applications is challenging. Engineers often need to manually examine logs, metrics and service interactions across multiple components.

Traditional monitoring tools can detect failures and generate alerts, but investigating why those failures occurred can require significant time and effort.

Proposed Solution

NexTrace introduces an AI investigation agent that:

- Analyses application logs and performance metrics.
- Identifies abnormal service behaviour.
- Correlates related failures across dependent services.
- Identifies probable root causes using supporting evidence.
- Generates incident investigation reports.
- Recommends corrective actions for engineering teams.

Key Features

- **Incident Detection:** Identifies predefined failure scenarios.
- **Root Cause Analysis:** Investigates probable causes of incidents.
- **Evidence Correlation:** Connects errors, metrics and service events.
- **AI Investigation Agent:** Generates structured investigation reports.
- **Incident Dashboard:** Displays incidents, affected services and findings.
- **Remediation Recommendations:** Suggests corrective actions requiring human approval.

Proposed Architecture

text
Simulated E-commerce Application
              |
       Logs and Metrics
              |
      Incident Detection
              |
       Evidence Collection
              |
      NexTrace Investigator
              |
       Root Cause Analysis
              |
         NexTrace Console


Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Dashboard | Streamlit |
| AI Integration | LLM API |
| Data Processing | Pandas |
| Data Storage | JSON / CSV |
| Version Control | Git and GitHub |

Demonstration Environment

The initial prototype will use a simulated e-commerce application with services such as:

- Authentication Service
- Product Service
- Cart Service
- Order Service
- Payment Service
- Database Service

The prototype will simulate different failure scenarios to demonstrate incident detection and investigation.

Project Status

Currently under development for CODERED'26.

The initial goal is to build a working prototype, conduct controlled incident simulations, evaluate investigation results and document the findings.

Future Scope

- Integration with real cloud-native environments.
- Kubernetes monitoring.
- Distributed tracing integration.
- Advanced anomaly detection.
- Automated remediation with human approval.

Project

Name: NexTrace  
**AI Agent:** NexTrace Investigator  
**Dashboard:** NexTrace Console  
**Hackathon:** CODERED'26
