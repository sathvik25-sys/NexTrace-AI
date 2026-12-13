import os
import json

from openai import OpenAI
from dotenv import load_dotenv

from src.incident_engine import simulate_incident

load_dotenv()

API_KEY = os.getenv("NVIDIA_API_KEY")

if not API_KEY:
    raise ValueError("NVIDIA_API_KEY not found in .env file")


client = OpenAI(
    api_key=API_KEY,
    base_url="https://integrate.api.nvidia.com/v1",
    timeout=120,
    max_retries=2
)

MODEL = "nvidia/nemotron-3-ultra-550b-a55b"


def investigate_incident(incident):

    # Do not expose the simulator's ground-truth label to the AI.
    evidence = {
        "timestamp": incident["timestamp"],
        "logs": incident["logs"],
        "metrics": incident["metrics"],
        "service_dependencies": {
            "Order Service": ["Payment Service", "Database Service"],
            "Payment Service": ["Database Service"],
            "Cart Service": ["Product Service", "Database Service"]
        }
    }

    prompt = f"""
    Investigate this application incident.

    EVIDENCE:
    {json.dumps(evidence, indent=2)}

    Perform a technical root cause investigation.

    Return the following sections:

    1. INCIDENT SUMMARY
    Explain what happened.

    2. AFFECTED SERVICES
    Identify services directly or indirectly affected.

    3. PROBABLE ROOT CAUSE
    Explain the most likely underlying cause.
    Do not confuse symptoms with root causes.

    4. SUPPORTING EVIDENCE
    Quote specific logs and metrics supporting your conclusion.

    5. IMPACT ANALYSIS
    Explain the potential impact on the application.

    6. RECOMMENDED ACTIONS
    Suggest practical corrective actions.

    7. CONFIDENCE
    Give a confidence level (High, Medium, Low)
    and explain any uncertainty.

    IMPORTANT:
        - Use only the supplied evidence.
        - Never invent logs, metrics or events.
        - Do not assume a previous baseline unless provided.
        - Do not claim that a specific internal mechanism,
        such as garbage collection or thread contention,
        caused the incident without evidence.
        - Clearly distinguish observed facts,
        probable explanations and unverified hypotheses.
        - Use the supplied dependency graph accurately.
        - Do not claim a service failed without supporting evidence.
        - If evidence is insufficient, explicitly say so.
        - Do not claim that you performed any remediation.
        """

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are NexTrace Investigator, "
                    "an expert cloud-native incident investigation agent."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2,
        max_tokens=1500
    )

    return response.choices[0].message.content


if __name__ == "__main__":

    incident = simulate_incident("faulty_deployment")

    print("\nStarting NexTrace Investigator...\n")

    report = investigate_incident(incident)

    print("=" * 65)
    print("NEXTRACE INVESTIGATION REPORT")
    print("=" * 65)

    print(report)