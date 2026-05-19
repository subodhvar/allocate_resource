from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from math import atan2, cos, radians, sin, sqrt
from typing import Any


UNASSIGNED_BASE_PENALTY = 90.0


@dataclass(slots=True)
class Resource:
    id: str
    name: str
    lat: float
    lon: float
    skills: set[str]
    available_start: int
    available_end: int
    max_jobs: int = 2


@dataclass(slots=True)
class Request:
    id: str
    title: str
    lat: float
    lon: float
    required_skills: set[str]
    start_hour: int
    duration_hours: int
    priority: int = 1

    @property
    def end_hour(self) -> int:
        return self.start_hour + self.duration_hours


@dataclass(slots=True)
class Assignment:
    request_id: str
    resource_id: str
    distance_km: float
    score: float
    explanation: str


@dataclass(slots=True)
class AllocationResult:
    algorithm: str
    assignments: list[Assignment]
    unassigned: list[dict[str, str]]
    metrics: dict[str, Any]


@dataclass(slots=True)
class Candidate:
    resource: Resource
    distance_km: float
    score: float
    explanation: str


@dataclass(slots=True)
class ScheduleState:
    assignments: list[tuple[int, int]] = field(default_factory=list)

    def is_available(self, start_hour: int, end_hour: int, max_jobs: int) -> bool:
        if len(self.assignments) >= max_jobs:
            return False
        for current_start, current_end in self.assignments:
            overlaps = not (end_hour <= current_start or start_hour >= current_end)
            if overlaps:
                return False
        return True


@dataclass(slots=True)
class AllocationWeights:
    load_penalty_per_job: float = 5.0
    priority_discount_factor: float = 2.0
    unassigned_base_penalty: float = UNASSIGNED_BASE_PENALTY
    unassigned_priority_penalty: float = 30.0


def parse_hour(value: str) -> int:
    return datetime.strptime(value, "%H:%M").hour


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_km = 6371.0
    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)
    a = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return radius_km * c


def _candidate_for(
    resource: Resource,
    request: Request,
    state: ScheduleState,
    weights: AllocationWeights,
) -> Candidate | None:
    if not request.required_skills.issubset(resource.skills):
        return None
    if request.start_hour < resource.available_start or request.end_hour > resource.available_end:
        return None
    if not state.is_available(request.start_hour, request.end_hour, resource.max_jobs):
        return None

    distance_km = haversine_km(resource.lat, resource.lon, request.lat, request.lon)
    load_penalty = len(state.assignments) * weights.load_penalty_per_job
    priority_discount = request.priority * weights.priority_discount_factor
    score = distance_km + load_penalty - priority_discount
    explanation = (
        f"distance={distance_km:.2f}km, load_penalty={load_penalty:.1f}, "
        f"priority_discount={priority_discount:.1f}"
    )
    return Candidate(resource=resource, distance_km=distance_km, score=score, explanation=explanation)


def _init_schedule(resources: list[Resource]) -> dict[str, ScheduleState]:
    return {resource.id: ScheduleState() for resource in resources}


def _sorted_requests(requests: list[Request]) -> list[Request]:
    return sorted(requests, key=lambda req: (req.start_hour, -req.priority))


def greedy_allocate(
    resources: list[Resource],
    requests: list[Request],
    weights: AllocationWeights | None = None,
) -> AllocationResult:
    weights = weights or AllocationWeights()
    schedule = _init_schedule(resources)
    assignments: list[Assignment] = []
    unassigned: list[dict[str, str]] = []

    for request in _sorted_requests(requests):
        candidates: list[Candidate] = []
        for resource in resources:
            candidate = _candidate_for(resource, request, schedule[resource.id], weights)
            if candidate:
                candidates.append(candidate)

        if not candidates:
            unassigned.append(
                {
                    "request_id": request.id,
                    "reason": "No available resource meeting skill + schedule constraints",
                }
            )
            continue

        best = min(candidates, key=lambda candidate: candidate.score)
        schedule[best.resource.id].assignments.append((request.start_hour, request.end_hour))
        assignments.append(
            Assignment(
                request_id=request.id,
                resource_id=best.resource.id,
                distance_km=best.distance_km,
                score=best.score,
                explanation=f"Greedy pick -> {best.explanation}",
            )
        )

    return AllocationResult(
        algorithm="greedy",
        assignments=assignments,
        unassigned=unassigned,
        metrics=_build_metrics(resources, requests, assignments, unassigned),
    )


def optimal_batch_allocate(
    resources: list[Resource],
    requests: list[Request],
    weights: AllocationWeights | None = None,
) -> AllocationResult:
    weights = weights or AllocationWeights()
    ordered_requests = _sorted_requests(requests)
    best_solution: dict[str, Any] = {
        "cost": float("inf"),
        "assignments": [],
        "unassigned": [],
    }

    def search(
        index: int,
        schedule: dict[str, ScheduleState],
        running_assignments: list[Assignment],
        running_unassigned: list[dict[str, str]],
        running_cost: float,
    ) -> None:
        if running_cost >= best_solution["cost"]:
            return

        if index == len(ordered_requests):
            best_solution["cost"] = running_cost
            best_solution["assignments"] = list(running_assignments)
            best_solution["unassigned"] = list(running_unassigned)
            return

        request = ordered_requests[index]

        # Option 1: leave the request unassigned with a steep priority-based penalty.
        unassigned_penalty = (
            weights.unassigned_base_penalty + request.priority * weights.unassigned_priority_penalty
        )
        running_unassigned.append(
            {
                "request_id": request.id,
                "reason": "Deferred in batch optimization due to global objective",
            }
        )
        search(index + 1, schedule, running_assignments, running_unassigned, running_cost + unassigned_penalty)
        running_unassigned.pop()

        # Option 2: assign to any feasible resource.
        for resource in resources:
            state = schedule[resource.id]
            candidate = _candidate_for(resource, request, state, weights)
            if not candidate:
                continue

            state.assignments.append((request.start_hour, request.end_hour))
            assignment = Assignment(
                request_id=request.id,
                resource_id=resource.id,
                distance_km=candidate.distance_km,
                score=candidate.score,
                explanation=f"Batch optimal -> {candidate.explanation}",
            )
            running_assignments.append(assignment)

            search(index + 1, schedule, running_assignments, running_unassigned, running_cost + candidate.score)

            running_assignments.pop()
            state.assignments.pop()

    search(0, _init_schedule(resources), [], [], 0.0)

    assignments = best_solution["assignments"]
    unassigned = best_solution["unassigned"]
    return AllocationResult(
        algorithm="batch_optimal",
        assignments=assignments,
        unassigned=unassigned,
        metrics=_build_metrics(resources, requests, assignments, unassigned),
    )


def _build_metrics(
    resources: list[Resource],
    requests: list[Request],
    assignments: list[Assignment],
    unassigned: list[dict[str, str]],
) -> dict[str, Any]:
    total_distance = sum(assignment.distance_km for assignment in assignments)
    total_score = sum(assignment.score for assignment in assignments)
    assigned_by_resource: dict[str, int] = {resource.id: 0 for resource in resources}

    for assignment in assignments:
        assigned_by_resource[assignment.resource_id] += 1

    total_capacity = sum(resource.max_jobs for resource in resources)
    utilization_pct = 0.0 if total_capacity == 0 else (len(assignments) / total_capacity) * 100
    coverage_pct = 0.0 if not requests else (len(assignments) / len(requests)) * 100

    return {
        "assigned_count": len(assignments),
        "unassigned_count": len(unassigned),
        "total_requests": len(requests),
        "total_distance_km": round(total_distance, 2),
        "total_score": round(total_score, 2),
        "avg_distance_km": round(total_distance / len(assignments), 2) if assignments else 0.0,
        "coverage_pct": round(coverage_pct, 1),
        "utilization_pct": round(utilization_pct, 1),
        "assigned_by_resource": assigned_by_resource,
    }


def serialize_result(result: AllocationResult) -> dict[str, Any]:
    return {
        "algorithm": result.algorithm,
        "assignments": [
            {
                "request_id": assignment.request_id,
                "resource_id": assignment.resource_id,
                "distance_km": round(assignment.distance_km, 2),
                "score": round(assignment.score, 2),
                "explanation": assignment.explanation,
            }
            for assignment in result.assignments
        ],
        "unassigned": result.unassigned,
        "metrics": result.metrics,
    }

