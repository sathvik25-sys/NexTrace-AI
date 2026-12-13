# NexTrace AI

**AI-powered microservice incident investigation platform**

> Don't just detect failures. Discover why they happen.

Built for **CODERED'26**.

## Overview

Modern applications depend on many services working together. A failure in one service can cascade into failed transactions, higher latency and downtime. Finding *why* it happened usually means digging through logs, metrics and service dependencies by hand.

NexTrace simulates an e-commerce microservice application, detects incidents with a rule-based detector, and asks an LLM agent (**NexTrace Investigator**, running on NVIDIA Nemotron) to produce an evidence-based root-cause report. Any recovery step goes through a **human approval gate**.

> **Everything is simulated.** No real infrastructure is monitored and no commands are executed.

## What works today

- Simulator with four scenarios: normal operation, database failure, high CPU, faulty deployment. Values are randomised within each scenario's range, so runs differ.
- Per-service metrics (CPU, latency, error rate, DB connections) and logs.
- Rule-based incident detector.
- Service health derived from each service's own metrics and its dependencies.
- LLM investigation report with a machine-readable root-cause category.
- Streamlit dashboard (**NexTrace Console**): overview, dependency map, log search, AI report, remediation approval gate, session history, report download.
- Offline fallback: if the AI service is unavailable, the app shows a previously saved report and labels it as cached.
- Unit tests for the detector and health logic, and an evaluation script that scores the AI against ground truth.

## Architecture

```mermaid
flowchart TD
    A[Simulated e-commerce services] --> B[Logs + per-service metrics]
    B --> C[Rule-based incident detector]
    B --> D[NexTrace Investigator<br/>NVIDIA Nemotron]
    C --> E[NexTrace Console<br/>Streamlit]
    D --> E
    E --> F[Human approval gate]
```

The simulator's ground-truth label is never sent to the AI.

### Services and dependencies

| Service | Depends on |
|---|---|
| Authentication | none |
| Product Service | none |
| Cart Service | Product Service, Database Service |
| Order Service | Payment Service, Database Service |
| Payment Service | Database Service |
| Database Service | none |

## Quick start

```bash
git clone https://github.com/sathvik25-sys/NexTrace-AI.git
cd NexTrace-AI

python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env        # Windows: copy .env.example .env
# edit .env and set NVIDIA_API_KEY

streamlit run app.py
```

Get a key from [build.nvidia.com](https://build.nvidia.com). The app starts without a key, but live AI reports need one.

## Tests and evaluation

```bash
# Detector and service-health tests (no API key needed)
python -m unittest discover -s tests

# Score the AI against ground truth (needs NVIDIA_API_KEY, makes 12 API calls)
python tests/evaluate_ai.py
```

The evaluation runs each scenario several times on different random variations. A run counts as correct only if the model's root-cause category matches the ground truth **and** the report was not cut off by the token limit. It also saves each scenario's first report to `reports/` and writes the summary to `reports/ai_evaluation.csv` and `reports/ai_evaluation.md`.

### Results

<!-- Run `python tests/evaluate_ai.py`, then paste the contents of reports/ai_evaluation.md here. -->

_Not yet recorded. Run the evaluation and paste the table here._

### Known limitations

- The data is simulated and the scenarios are simple, so detection accuracy on this data says little about real systems.
- The remediation playbooks are illustrative examples, not derived from the incident evidence.
- Metrics are single snapshots, not time series.
- LLM output can still be wrong. The report is a starting point for an engineer, not a verdict.

## Technology

| Component | Technology |
|---|---|
| Language | Python |
| Dashboard | Streamlit |
| AI | NVIDIA Nemotron via the OpenAI-compatible NVIDIA API |
| Data processing | Pandas |
| Version control | Git and GitHub |

## Project structure

```text
app.py                  Streamlit dashboard (NexTrace Console)
src/incident_engine.py  Simulator, detector, service health
src/investigator.py     LLM investigation agent
tests/                  Unit tests and AI evaluation script
reports/                Saved reports and evaluation results
```

## Future scope

- Real cloud-native environments and Kubernetes monitoring
- Distributed tracing integration
- Time-series anomaly detection
- Automated remediation with human approval
- Treating real logs as untrusted input (prompt-injection hardening)

## Project

**Name:** NexTrace  
**AI agent:** NexTrace Investigator  
**Dashboard:** NexTrace Console  
**Hackathon:** CODERED'26