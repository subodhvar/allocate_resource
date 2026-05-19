import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from allocator.algorithms import (
    AllocationWeights,
    Request,
    Resource,
    greedy_allocate,
    optimal_batch_allocate,
    serialize_result,
)
from allocator.data import sample_requests, sample_resources, serialize_requests, serialize_resources


@require_http_methods(["GET"])
def dashboard(request):
    return render(request, "allocator/dashboard.html")


def _parse_skill_values(values: object) -> set[str]:
    if isinstance(values, list):
        return {str(value).strip() for value in values if str(value).strip()}
    if isinstance(values, str):
        return {item.strip() for item in values.split(",") if item.strip()}
    raise ValueError("Skills must be a list or comma-separated string")


def _resource_from_payload(item: dict[str, object], index: int) -> Resource:
    return Resource(
        id=str(item.get("id") or f"resource-{index}"),
        name=str(item.get("name") or f"Resource {index}"),
        lat=float(item["lat"]),
        lon=float(item["lon"]),
        skills=_parse_skill_values(item.get("skills", [])),
        available_start=int(item["available_start"]),
        available_end=int(item["available_end"]),
        max_jobs=int(item.get("max_jobs", 2)),
    )


def _request_from_payload(item: dict[str, object], index: int) -> Request:
    return Request(
        id=str(item.get("id") or f"request-{index}"),
        title=str(item.get("title") or f"Request {index}"),
        lat=float(item["lat"]),
        lon=float(item["lon"]),
        required_skills=_parse_skill_values(item.get("required_skills", [])),
        start_hour=int(item["start_hour"]),
        duration_hours=int(item.get("duration_hours", 1)),
        priority=int(item.get("priority", 1)),
    )


def _weights_from_payload(raw_weights: object) -> AllocationWeights:
    if not isinstance(raw_weights, dict):
        return AllocationWeights()
    return AllocationWeights(
        load_penalty_per_job=float(raw_weights.get("load_penalty_per_job", 5.0)),
        priority_discount_factor=float(raw_weights.get("priority_discount_factor", 2.0)),
        unassigned_base_penalty=float(raw_weights.get("unassigned_base_penalty", 90.0)),
        unassigned_priority_penalty=float(raw_weights.get("unassigned_priority_penalty", 30.0)),
    )


def _serialize_weights(weights: AllocationWeights) -> dict[str, float]:
    return {
        "load_penalty_per_job": weights.load_penalty_per_job,
        "priority_discount_factor": weights.priority_discount_factor,
        "unassigned_base_penalty": weights.unassigned_base_penalty,
        "unassigned_priority_penalty": weights.unassigned_priority_penalty,
    }


def _build_payload(resources: list[Resource], requests: list[Request], weights: AllocationWeights) -> dict[str, object]:
    greedy_result = greedy_allocate(resources, requests, weights)
    batch_result = optimal_batch_allocate(resources, requests, weights)

    return {
        "scenario": "Field Service Technician Allocation",
        "resources": serialize_resources(resources),
        "requests": serialize_requests(requests),
        "weights": _serialize_weights(weights),
        "results": {
            "greedy": serialize_result(greedy_result),
            "batch_optimal": serialize_result(batch_result),
        },
    }


@csrf_exempt
@require_http_methods(["GET", "POST"])
def allocate_api(request):
    if request.method == "GET":
        return JsonResponse(_build_payload(sample_resources(), sample_requests(), AllocationWeights()))

    try:
        body = json.loads(request.body or "{}")
        raw_resources = body.get("resources", [])
        raw_requests = body.get("requests", [])
        if not isinstance(raw_resources, list) or not isinstance(raw_requests, list):
            raise ValueError("resources and requests must be arrays")

        resources = [_resource_from_payload(item, i + 1) for i, item in enumerate(raw_resources)]
        requests = [_request_from_payload(item, i + 1) for i, item in enumerate(raw_requests)]
        weights = _weights_from_payload(body.get("weights", {}))
    except (ValueError, TypeError, KeyError, json.JSONDecodeError) as exc:
        return JsonResponse({"error": f"Invalid payload: {exc}"}, status=400)

    return JsonResponse(_build_payload(resources, requests, weights))

