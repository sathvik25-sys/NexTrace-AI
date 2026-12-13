"""NexTrace incident engine: simulator, rule-based detector and service health.

Each simulated incident has:
  * per-service metrics (units are in the key names)
  * log lines
  * a flat "metrics" summary (peak values) used by the dashboard tiles
  * a ground-truth label (never shown to the AI)

Values are randomised within scenario-specific ranges, so repeated runs differ
slightly. Pass `seed` for reproducible results.
"""

import random
from datetime import datetime

SERVICES = [
    "Authentication",
    "Product Service",
    "Cart Service",
    "Order Service",
    "Payment Service",
    "Database Service",
]

# "A": [B, C] means A depends on B and C.
SERVICE_DEPENDENCIES = {
    "Authentication": [],
    "Product Service": [],
    "Cart Service": ["Product Service", "Database Service"],
    "Order Service": ["Payment Service", "Database Service"],
    "Payment Service": ["Database Service"],
    "Database Service": [],
}

SCENARIOS = ["normal", "database_failure", "high_cpu", "faulty_deployment"]

CPU_THRESHOLD = 90          # percent
ERROR_RATE_THRESHOLD = 5    # percent (peak across services)

LOGS = {
    "normal": [
        "INFO: Authentication successful",
        "INFO: Product service responded successfully",
        "INFO: Order created successfully",
        "INFO: Payment completed successfully",
    ],
    "database_failure": [
        "INFO: Order request received",
        "ERROR: Database connection refused",
        "ERROR: Payment service failed to retrieve transaction",
        "ERROR: Order service failed to save order",
    ],
    "high_cpu": [
        "INFO: Product service running",
        "WARNING: CPU usage exceeded threshold",
        "WARNING: Response latency increasing",
        "ERROR: Request timeout detected",
    ],
    "faulty_deployment": [
        "INFO: New application version deployed",
        "WARNING: Application configuration changed",
        "ERROR: Payment service configuration invalid",
        "ERROR: Order processing failed",
    ],
}

# (cpu %, response time ms) healthy ranges per service
_HEALTHY_RANGES = {
    "Authentication": ((10, 35), (40, 120)),
    "Product Service": ((20, 45), (80, 200)),
    "Cart Service": ((15, 40), (90, 220)),
    "Order Service": ((20, 50), (120, 280)),
    "Payment Service": ((20, 50), (150, 300)),
    "Database Service": ((15, 45), (5, 30)),
}


def _int(rng, low, high):
    return rng.randint(low, high)


def _float(rng, low, high):
    return round(rng.uniform(low, high), 1)


def _healthy_service(rng, name):
    (cpu_lo, cpu_hi), (rt_lo, rt_hi) = _HEALTHY_RANGES[name]
    metrics = {
        "cpu_usage_percent": _int(rng, cpu_lo, cpu_hi),
        "response_time_ms": _int(rng, rt_lo, rt_hi),
        "error_rate_percent": _float(rng, 0.0, 0.8),
    }
    if name == "Database Service":
        metrics["active_connections"] = _int(rng, 15, 30)
    return metrics


def _build_service_metrics(scenario, rng):
    sm = {name: _healthy_service(rng, name) for name in SERVICES}

    if scenario == "database_failure":
        sm["Database Service"] = {
            "cpu_usage_percent": _int(rng, 5, 20),
            "active_connections": 0,
        }
        sm["Payment Service"].update(
            response_time_ms=_int(rng, 2000, 3200),
            error_rate_percent=_float(rng, 30, 55),
        )
        sm["Order Service"].update(
            response_time_ms=_int(rng, 2200, 3600),
            error_rate_percent=_float(rng, 35, 60),
        )

    elif scenario == "high_cpu":
        sm["Product Service"].update(
            cpu_usage_percent=_int(rng, 92, 99),
            response_time_ms=_int(rng, 2800, 3600),
            error_rate_percent=_float(rng, 12, 19),
        )
        sm["Cart Service"].update(
            response_time_ms=_int(rng, 600, 950),
            error_rate_percent=_float(rng, 1, 3),
        )

    elif scenario == "faulty_deployment":
        sm["Payment Service"].update(
            response_time_ms=_int(rng, 1500, 2200),
            error_rate_percent=_float(rng, 25, 40),
        )
        sm["Order Service"].update(
            response_time_ms=_int(rng, 1600, 2400),
            error_rate_percent=_float(rng, 28, 45),
        )

    return sm


def summarize_metrics(service_metrics):
    """Flat peak-value summary used by the dashboard tiles."""

    def peak(key):
        values = [m[key] for m in service_metrics.values() if m.get(key) is not None]
        return max(values) if values else None

    return {
        "cpu_usage": peak("cpu_usage_percent"),
        "response_time": peak("response_time_ms"),
        "database_connections": service_metrics.get("Database Service", {}).get(
            "active_connections"
        ),
        "error_rate": peak("error_rate_percent"),
    }


def simulate_incident(scenario, seed=None):
    if scenario not in LOGS:
        raise ValueError(f"Unknown incident scenario: {scenario}")

    rng = random.Random(seed)
    service_metrics = _build_service_metrics(scenario, rng)

    return {
        "timestamp": datetime.now().isoformat(),
        "scenario": scenario,
        "logs": list(LOGS[scenario]),
        "service_metrics": service_metrics,
        "metrics": summarize_metrics(service_metrics),
        "ground_truth": scenario,
    }


def detect_incident(data):
    """Rule-based detector. Returns a scenario label or 'unknown_incident'."""
    service_metrics = data.get("service_metrics", {})
    logs = [str(line).lower() for line in data.get("logs", [])]

    db_connections = service_metrics.get("Database Service", {}).get("active_connections")
    if db_connections == 0 or any("connection refused" in line for line in logs):
        return "database_failure"

    if any(
        (m.get("cpu_usage_percent") or 0) > CPU_THRESHOLD
        for m in service_metrics.values()
    ):
        return "high_cpu"

    if any("configuration invalid" in line for line in logs):
        return "faulty_deployment"

    peak_error = summarize_metrics(service_metrics)["error_rate"] or 0
    if peak_error > ERROR_RATE_THRESHOLD:
        return "unknown_incident"

    return "normal"


_PROPAGATING = {"Down", "Affected", "Degraded"}


def assess_service_health(service_metrics):
    """Derive a status for every service from its own metrics.

    A service that looks healthy but depends on a Down/Affected/Degraded
    service is shown as 'At Risk'.
    """
    base = {}
    for name in SERVICES:
        m = service_metrics.get(name, {})
        error = m.get("error_rate_percent") or 0
        cpu = m.get("cpu_usage_percent") or 0
        latency = m.get("response_time_ms") or 0

        if m.get("active_connections") == 0:
            base[name] = "Down"
        elif error >= 20:
            base[name] = "Affected"
        elif cpu > CPU_THRESHOLD or latency > 1000:
            base[name] = "Degraded"
        elif error >= 2 or latency > 500:
            base[name] = "At Risk"
        else:
            base[name] = "Healthy"

    final = dict(base)
    for name, status in base.items():
        if status == "Healthy" and any(
            base.get(dep) in _PROPAGATING for dep in SERVICE_DEPENDENCIES[name]
        ):
            final[name] = "At Risk"
    return final


if __name__ == "__main__":
    for scenario in SCENARIOS:
        incident = simulate_incident(scenario)
        print("\n" + "=" * 50)
        print("SCENARIO:", scenario)
        print("DETECTED:", detect_incident(incident))
        print("GROUND TRUTH:", incident["ground_truth"])
        print("SUMMARY METRICS:", incident["metrics"])
        print("HEALTH:", assess_service_health(incident["service_metrics"]))
        print("LOGS:")
        for line in incident["logs"]:
            print("  ", line)