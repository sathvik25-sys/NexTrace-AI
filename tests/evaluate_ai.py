"""Evaluate NexTrace Investigator against the simulator's ground truth.

Usage (from the project root):
    python tests/evaluate_ai.py

For each scenario it runs the detector and the LLM RUNS times on different
random variations of the incident. The LLM must output a root-cause category;
a run counts as correct only if the category matches the ground truth AND the
report was not cut off by the token limit.

Outputs:
    reports/<scenario>_report.md   first report of each scenario (also used by
                                   the app as an offline fallback)
    reports/ai_evaluation.csv      summary table
    reports/ai_evaluation.md       the same table, ready to paste in the README
"""

import csv
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.incident_engine import SCENARIOS, detect_incident, simulate_incident  # noqa: E402
from src.investigator import MODEL, investigate  # noqa: E402

REPORT_DIR = ROOT / "reports"
RUNS = 3
PAUSE_SECONDS = 2  # stay well below the 40 requests/minute limit


def main():
    REPORT_DIR.mkdir(exist_ok=True)
    rows = []

    for scenario in SCENARIOS:
        print("\n" + "=" * 60)
        print("SCENARIO:", scenario)
        print("=" * 60)

        detector_correct = ai_correct = truncated = api_errors = 0

        for run in range(RUNS):
            incident = simulate_incident(scenario, seed=run)

            if detect_incident(incident) == incident["ground_truth"]:
                detector_correct += 1

            try:
                out = investigate(incident)  # ground truth is not passed to the AI
            except Exception as error:
                api_errors += 1
                print(f"  run {run + 1}: API error: {error}")
                continue

            is_truncated = out["truncated"]
            is_correct = out["category"] == incident["ground_truth"] and not is_truncated
            ai_correct += is_correct
            truncated += is_truncated
            print(
                f"  run {run + 1}: category={out['category']} "
                f"truncated={is_truncated} -> {'PASS' if is_correct else 'FAIL'}"
            )

            if run == 0 and not is_truncated:
                (REPORT_DIR / f"{scenario}_report.md").write_text(out["report"], encoding="utf-8")

            time.sleep(PAUSE_SECONDS)

        rows.append({
            "scenario": scenario,
            "runs": RUNS,
            "detector_correct": detector_correct,
            "ai_correct": ai_correct,
            "ai_truncated": truncated,
            "api_errors": api_errors,
            "ai_accuracy": f"{ai_correct / RUNS:.0%}",
        })

    with open(REPORT_DIR / "ai_evaluation.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        f"Model: `{MODEL}` · {RUNS} runs per scenario",
        "",
        "| Scenario | Detector correct | AI correct | AI truncated | API errors | AI accuracy |",
        "|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['scenario']} | {r['detector_correct']}/{r['runs']} | "
            f"{r['ai_correct']}/{r['runs']} | {r['ai_truncated']} | "
            f"{r['api_errors']} | {r['ai_accuracy']} |"
        )
    table = "\n".join(lines)
    (REPORT_DIR / "ai_evaluation.md").write_text(table + "\n", encoding="utf-8")

    print("\n" + "=" * 60)
    print(table)
    print("\nSaved: reports/ai_evaluation.csv and reports/ai_evaluation.md")


if __name__ == "__main__":
    main()