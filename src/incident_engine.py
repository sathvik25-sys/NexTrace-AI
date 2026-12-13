import random
from datetime import datetime


def simulate_incident(scenario):

    timestamp = datetime.now().isoformat()

    logs = []
    metrics = {}
    ground_truth = "normal"

    if scenario == "normal":

        logs = [
            "INFO: Authentication successful",
            "INFO: Product service responded successfully",
            "INFO: Order created successfully",
            "INFO: Payment completed successfully"
        ]

        metrics = {
            "cpu_usage": 35,
            "response_time": 120,
            "database_connections": 20,
            "error_rate": 0
        }

    elif scenario == "database_failure":

        logs = [
            "INFO: Order request received",
            "ERROR: Database connection refused",
            "ERROR: Payment service failed to retrieve transaction",
            "ERROR: Order service failed to save order"
        ]

        metrics = {
            "cpu_usage": 40,
            "response_time": 2500,
            "database_connections": 0,
            "error_rate": 45
        }

        ground_truth = "database_failure"

    elif scenario == "high_cpu":

        logs = [
            "INFO: Product service running",
            "WARNING: CPU usage exceeded threshold",
            "WARNING: Response latency increasing",
            "ERROR: Request timeout detected"
        ]

        metrics = {
            "cpu_usage": 96,
            "response_time": 3200,
            "database_connections": 25,
            "error_rate": 18
        }

        ground_truth = "high_cpu"

    elif scenario == "faulty_deployment":

        logs = [
            "INFO: New application version deployed",
            "WARNING: Application configuration changed",
            "ERROR: Payment service configuration invalid",
            "ERROR: Order processing failed"
        ]

        metrics = {
            "cpu_usage": 45,
            "response_time": 1800,
            "database_connections": 22,
            "error_rate": 32
        }

        ground_truth = "faulty_deployment"

    else:
        raise ValueError("Unknown incident scenario")

    return {
        "timestamp": timestamp,
        "scenario": scenario,
        "logs": logs,
        "metrics": metrics,
        "ground_truth": ground_truth
    }


def detect_incident(data):

    metrics = data["metrics"]
    logs = data["logs"]

    if metrics["database_connections"] == 0:
        return "database_failure"

    if metrics["cpu_usage"] > 90:
        return "high_cpu"

    if any("configuration invalid" in log for log in logs):
        return "faulty_deployment"

    if metrics["error_rate"] > 0:
        return "unknown_incident"

    return "normal"


if __name__ == "__main__":

    scenarios = [
        "normal",
        "database_failure",
        "high_cpu",
        "faulty_deployment"
    ]

    for scenario in scenarios:

        result = simulate_incident(scenario)

        detected = detect_incident(result)

        print("\n" + "=" * 50)
        print("SCENARIO:", scenario)
        print("DETECTED:", detected)
        print("GROUND TRUTH:", result["ground_truth"])
        print("METRICS:", result["metrics"])
        print("LOGS:")

        for log in result["logs"]:
            print(" ", log)