"""NexTrace Investigator: asks an LLM (NVIDIA Nemotron) for a root-cause report."""

import json
import os
import re

from dotenv import load_dotenv
from openai import OpenAI

from src.incident_engine import SERVICE_DEPENDENCIES, simulate_incident

load_dotenv()

MODEL = os.getenv("NEXTRACE_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")
BASE_URL = "https://integrate.api.nvidia.com/v1"
CATEGORIES = ["normal", "database_failure", "high_cpu", "faulty_deployment", "unknown"]

_client = None


def _get_client():
    """Create the API client on first use, so the app can start without a key."""
    global _client
    if _client is None:
        key = os.getenv("NVIDIA_API_KEY")
        if not key:
            raise RuntimeError("NVIDIA_API_KEY is missing. Add it to your .env file.")
        _client = OpenAI(
            api_key=key,
            base_url=BASE_URL,
            timeout=float(os.getenv("NEXTRACE_TIMEOUT", "90")),
            max_retries=1,
        )
    return _client


def _build_evidence(incident):
    # The simulator's ground-truth label is deliberately NOT included.
    return {
        "timestamp": incident["timestamp"],
        "logs": incident["logs"],
        "service_metrics": incident["service_metrics"],
        "metric_notes": (
            "Units are in the key names. A service with no response_time_ms or "
            "error_rate_percent key did not report them."
        ),
        "service_dependencies": SERVICE_DEPENDENCIES,  # "A": [B] means A depends on B
    }


PROMPT = """Investigate this application incident.

EVIDENCE:
{evidence}

The FIRST line of your answer must be exactly:
ROOT_CAUSE_CATEGORY: <one of {categories}>

Then write these sections, concisely (under 600 words in total):
1. INCIDENT SUMMARY
2. AFFECTED SERVICES
3. PROBABLE ROOT CAUSE (do not confuse symptoms with root causes)
4. SUPPORTING EVIDENCE (quote specific logs and metrics)
5. IMPACT ANALYSIS
6. RECOMMENDED ACTIONS
7. CONFIDENCE (High/Medium/Low, and the uncertainty)

RULES:
- Use only the supplied evidence. Never invent logs, metrics, versions or events.
- List a service as affected only if a log or metric names it, or it depends
  (per the dependency graph) on a service that failed. Otherwise say
  "no evidence of impact".
- Do not assume baselines, internal mechanisms or synchronous/asynchronous
  behaviour unless the evidence states it.
- Separate observed facts, probable explanations and unverified hypotheses.
- If the evidence shows no incident, say so and use the category "normal".
- Do not claim you performed any remediation.
"""


def investigate(incident):
    """Run the investigation.

    Returns {"report": str, "category": str, "truncated": bool}.
    Raises RuntimeError / openai errors if the call fails.
    """
    prompt = PROMPT.format(
        evidence=json.dumps(_build_evidence(incident), indent=2),
        categories=", ".join(CATEGORIES),
    )

    response = _get_client().chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are NexTrace Investigator, an expert cloud-native "
                    "incident investigation agent."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.2,
        max_tokens=3000,
    )

    choice = response.choices[0]
    text = (choice.message.content or "").strip()
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    if not text:
        raise RuntimeError("The model returned an empty response.")

    match = re.search(r"ROOT_CAUSE_CATEGORY\W*([A-Za-z_]+)", text[:400])
    category = match.group(1).lower() if match else "unknown"
    if category not in CATEGORIES:
        category = "unknown"

    report = re.sub(
        r"^.*ROOT_CAUSE_CATEGORY.*\n?", "", text, count=1, flags=re.MULTILINE
    ).strip()

    return {
        "report": report,
        "category": category,
        "truncated": choice.finish_reason == "length",
    }


def investigate_incident(incident):
    """Backwards-compatible wrapper that returns only the report text."""
    result = investigate(incident)
    report = result["report"]
    if result["truncated"]:
        report += "\n\n> ⚠️ This report was cut off by the token limit."
    return report


if __name__ == "__main__":
    incident = simulate_incident("faulty_deployment")

    print("\nStarting NexTrace Investigator...\n")
    result = investigate(incident)

    print("=" * 65)
    print("NEXTRACE INVESTIGATION REPORT")
    print("Category:", result["category"], "| truncated:", result["truncated"])
    print("=" * 65)
    print(result["report"])