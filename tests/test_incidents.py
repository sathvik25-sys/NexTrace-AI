import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.incident_engine import (  # noqa: E402
    SCENARIOS,
    SERVICES,
    assess_service_health,
    detect_incident,
    simulate_incident,
)

SEEDS = range(200)


class TestIncidentDetection(unittest.TestCase):

    def test_detection_matches_ground_truth_across_random_variation(self):
        for scenario in SCENARIOS:
            for seed in SEEDS:
                with self.subTest(scenario=scenario, seed=seed):
                    incident = simulate_incident(scenario, seed=seed)
                    self.assertEqual(detect_incident(incident), incident["ground_truth"])

    def test_all_scenarios_have_ground_truth(self):
        for scenario in SCENARIOS:
            self.assertEqual(simulate_incident(scenario)["ground_truth"], scenario)

    def test_unknown_scenario_raises(self):
        with self.assertRaises(ValueError):
            simulate_incident("does_not_exist")

    def test_seed_is_reproducible_and_seeds_differ(self):
        a = simulate_incident("high_cpu", seed=1)["service_metrics"]
        b = simulate_incident("high_cpu", seed=1)["service_metrics"]
        c = simulate_incident("high_cpu", seed=2)["service_metrics"]
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_unclassified_anomaly_is_reported_as_unknown(self):
        incident = simulate_incident("normal", seed=0)
        incident["service_metrics"]["Order Service"]["error_rate_percent"] = 12.0
        incident["logs"] = ["ERROR: Something unexpected happened"]
        self.assertEqual(detect_incident(incident), "unknown_incident")

    def test_detector_tolerates_missing_metrics(self):
        self.assertEqual(detect_incident({"logs": [], "service_metrics": {}}), "normal")


class TestServiceHealth(unittest.TestCase):

    def status(self, scenario, seed=0):
        return assess_service_health(simulate_incident(scenario, seed=seed)["service_metrics"])

    def test_normal_everything_healthy(self):
        for seed in SEEDS:
            health = self.status("normal", seed)
            self.assertTrue(all(v == "Healthy" for v in health.values()), health)

    def test_database_failure(self):
        for seed in SEEDS:
            health = self.status("database_failure", seed)
            self.assertEqual(health["Database Service"], "Down")
            self.assertEqual(health["Payment Service"], "Affected")
            self.assertEqual(health["Order Service"], "Affected")
            self.assertEqual(health["Cart Service"], "At Risk")
            self.assertEqual(health["Authentication"], "Healthy")

    def test_high_cpu(self):
        for seed in SEEDS:
            health = self.status("high_cpu", seed)
            self.assertEqual(health["Product Service"], "Degraded")
            self.assertEqual(health["Cart Service"], "At Risk")
            self.assertEqual(health["Database Service"], "Healthy")

    def test_faulty_deployment(self):
        for seed in SEEDS:
            health = self.status("faulty_deployment", seed)
            self.assertEqual(health["Payment Service"], "Affected")
            self.assertEqual(health["Order Service"], "Affected")
            self.assertEqual(health["Database Service"], "Healthy")

    def test_every_service_gets_a_status(self):
        self.assertEqual(set(self.status("normal")), set(SERVICES))


if __name__ == "__main__":
    unittest.main()