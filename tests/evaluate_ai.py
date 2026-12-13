import os
import csv

from src.incident_engine import simulate_incident
from src.investigator import investigate_incident


SCENARIOS = [
    "normal",
    "database_failure",
    "high_cpu",
    "faulty_deployment"
]

EXPECTED_KEYWORDS = {
    "normal": ["normal", "no incident", "no abnormal"],
    "database_failure": ["database", "connection refused"],
    "high_cpu": ["cpu", "saturation"],
    "faulty_deployment": ["configuration", "invalid"]
}


def evaluate_report(scenario, report):

    report_lower = report.lower()

    keywords = EXPECTED_KEYWORDS[scenario]

    if scenario == "normal":
        return any(word in report_lower for word in keywords)

    return all(word in report_lower for word in keywords)


def main():

    os.makedirs("reports", exist_ok=True)

    results = []

    for scenario in SCENARIOS:

        print("\n" + "=" * 60)
        print("INVESTIGATING:", scenario)
        print("=" * 60)

        incident = simulate_incident(scenario)

        # Ground truth is not passed to the AI.
        report = investigate_incident(incident)

        filename = f"reports/{scenario}_report.txt"

        with open(filename, "w", encoding="utf-8") as file:
            file.write(report)

        passed = evaluate_report(scenario, report)

        results.append({
            "scenario": scenario,
            "expected_root_cause": incident["ground_truth"],
            "keyword_check": "PASS" if passed else "REVIEW",
            "report_file": filename
        })

        print("Evaluation:", "PASS" if passed else "REVIEW")
        print("Report saved:", filename)

    with open(
        "reports/ai_evaluation.csv",
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=results[0].keys()
        )

        writer.writeheader()
        writer.writerows(results)

    print("\n" + "=" * 60)
    print("AI INVESTIGATION EVALUATION")
    print("=" * 60)

    for result in results:
        print(
            result["scenario"],
            ":", result["keyword_check"]
        )

    passed_count = sum(
        r["keyword_check"] == "PASS"
        for r in results
    )

    print(f"\nKeyword checks passed: {passed_count}/{len(results)}")
    print("Results saved to reports/ai_evaluation.csv")


if __name__ == "__main__":
    main()