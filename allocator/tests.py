import json

from django.test import Client, TestCase

from allocator.algorithms import Request, Resource, greedy_allocate, optimal_batch_allocate


class AllocationAlgorithmTests(TestCase):
    def test_hard_constraints_are_enforced(self):
        resources = [
            Resource(
                id="r1",
                name="Only HVAC",
                lat=40.7,
                lon=-73.9,
                skills={"hvac"},
                available_start=8,
                available_end=12,
                max_jobs=1,
            )
        ]
        requests = [
            Request(
                id="q1",
                title="Needs network",
                lat=40.71,
                lon=-73.92,
                required_skills={"network"},
                start_hour=9,
                duration_hours=1,
                priority=2,
            )
        ]

        greedy_result = greedy_allocate(resources, requests)
        self.assertEqual(greedy_result.metrics["assigned_count"], 0)
        self.assertEqual(greedy_result.metrics["unassigned_count"], 1)

    def test_batch_optimal_is_not_worse_than_greedy(self):
        resources = [
            Resource(
                id="r1",
                name="A",
                lat=40.70,
                lon=-74.00,
                skills={"network", "electrical"},
                available_start=8,
                available_end=17,
                max_jobs=2,
            ),
            Resource(
                id="r2",
                name="B",
                lat=40.85,
                lon=-73.88,
                skills={"network"},
                available_start=8,
                available_end=17,
                max_jobs=2,
            ),
        ]
        requests = [
            Request(
                id="q1",
                title="Downtown switch",
                lat=40.71,
                lon=-74.01,
                required_skills={"network"},
                start_hour=9,
                duration_hours=2,
                priority=1,
            ),
            Request(
                id="q2",
                title="Uptown switch",
                lat=40.84,
                lon=-73.87,
                required_skills={"network"},
                start_hour=9,
                duration_hours=2,
                priority=3,
            ),
        ]

        greedy_result = greedy_allocate(resources, requests)
        batch_result = optimal_batch_allocate(resources, requests)

        self.assertLessEqual(batch_result.metrics["total_score"], greedy_result.metrics["total_score"])
        self.assertGreaterEqual(batch_result.metrics["assigned_count"], greedy_result.metrics["assigned_count"])


class AllocationApiTests(TestCase):
    def test_allocate_api_returns_both_algorithms(self):
        client = Client()
        response = client.get("/api/allocate/")
        self.assertEqual(response.status_code, 200)

        payload = response.json()
        self.assertIn("results", payload)
        self.assertIn("greedy", payload["results"])
        self.assertIn("batch_optimal", payload["results"])

        for key in ["greedy", "batch_optimal"]:
            self.assertIn("metrics", payload["results"][key])
            self.assertIn("assignments", payload["results"][key])

    def test_allocate_api_accepts_custom_post_payload(self):
        client = Client()
        payload = {
            "resources": [
                {
                    "id": "r1",
                    "name": "North Tech",
                    "lat": 40.75,
                    "lon": -73.98,
                    "skills": ["network", "security"],
                    "available_start": 8,
                    "available_end": 18,
                    "max_jobs": 2,
                }
            ],
            "requests": [
                {
                    "id": "rq-1",
                    "title": "Switch reboot",
                    "lat": 40.74,
                    "lon": -73.97,
                    "required_skills": ["network"],
                    "start_hour": 10,
                    "duration_hours": 1,
                    "priority": 3,
                }
            ],
            "weights": {
                "load_penalty_per_job": 4.0,
                "priority_discount_factor": 1.5,
                "unassigned_base_penalty": 80,
                "unassigned_priority_penalty": 25,
            },
        }
        response = client.post(
            "/api/allocate/",
            data=json.dumps(payload),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)

        body = response.json()
        self.assertEqual(body["weights"]["load_penalty_per_job"], 4.0)
        self.assertEqual(body["results"]["greedy"]["metrics"]["assigned_count"], 1)

    def test_allocate_api_rejects_invalid_post_payload(self):
        client = Client()
        response = client.post(
            "/api/allocate/",
            data=json.dumps({"resources": "bad", "requests": []}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())

