import unittest

from src.incident_engine import simulate_incident, detect_incident


class TestIncidentDetection(unittest.TestCase):

    def setUp(self):
        self.scenarios = [
            "normal",
            "database_failure",
            "high_cpu",
            "faulty_deployment"
        ]

    def test_incident_detection(self):

        for scenario in self.scenarios:

            with self.subTest(scenario=scenario):

                incident = simulate_incident(scenario)

                detected = detect_incident(incident)

                expected = incident["ground_truth"]

                self.assertEqual(
                    detected,
                    expected,
                    f"Failed for scenario: {scenario}"
                )

    def test_all_scenarios_have_ground_truth(self):

        for scenario in self.scenarios:

            incident = simulate_incident(scenario)

            self.assertIsNotNone(
                incident["ground_truth"]
            )


if __name__ == "__main__":
    unittest.main()