from allocator.algorithms import Request, Resource, parse_hour


def sample_resources() -> list[Resource]:
    return [
        Resource(
            id="tech-1",
            name="Alex",
            lat=40.7580,
            lon=-73.9855,
            skills={"electrical", "network"},
            available_start=parse_hour("08:00"),
            available_end=parse_hour("17:00"),
            max_jobs=3,
        ),
        Resource(
            id="tech-2",
            name="Priya",
            lat=40.7306,
            lon=-73.9352,
            skills={"hvac", "electrical"},
            available_start=parse_hour("09:00"),
            available_end=parse_hour("18:00"),
            max_jobs=3,
        ),
        Resource(
            id="tech-3",
            name="Morgan",
            lat=40.7128,
            lon=-74.0060,
            skills={"network", "security"},
            available_start=parse_hour("07:00"),
            available_end=parse_hour("15:00"),
            max_jobs=2,
        ),
        Resource(
            id="tech-4",
            name="Sam",
            lat=40.6782,
            lon=-73.9442,
            skills={"electrical", "security", "hvac"},
            available_start=parse_hour("10:00"),
            available_end=parse_hour("19:00"),
            max_jobs=2,
        ),
    ]


def sample_requests() -> list[Request]:
    return [
        Request(
            id="req-101",
            title="Server room switch issue",
            lat=40.7549,
            lon=-73.9840,
            required_skills={"network"},
            start_hour=parse_hour("09:00"),
            duration_hours=2,
            priority=3,
        ),
        Request(
            id="req-102",
            title="HVAC alarm onsite",
            lat=40.7411,
            lon=-73.9897,
            required_skills={"hvac"},
            start_hour=parse_hour("11:00"),
            duration_hours=2,
            priority=2,
        ),
        Request(
            id="req-103",
            title="Warehouse camera outage",
            lat=40.7282,
            lon=-73.7949,
            required_skills={"security"},
            start_hour=parse_hour("10:00"),
            duration_hours=3,
            priority=2,
        ),
        Request(
            id="req-104",
            title="Power quality inspection",
            lat=40.6500,
            lon=-73.9496,
            required_skills={"electrical"},
            start_hour=parse_hour("13:00"),
            duration_hours=2,
            priority=1,
        ),
        Request(
            id="req-105",
            title="Branch office network drop",
            lat=40.8448,
            lon=-73.8648,
            required_skills={"network"},
            start_hour=parse_hour("14:00"),
            duration_hours=2,
            priority=3,
        ),
        Request(
            id="req-106",
            title="Cooling unit service",
            lat=40.7061,
            lon=-74.0086,
            required_skills={"hvac"},
            start_hour=parse_hour("16:00"),
            duration_hours=2,
            priority=2,
        ),
    ]


def serialize_resources(resources: list[Resource]) -> list[dict[str, object]]:
    return [
        {
            "id": resource.id,
            "name": resource.name,
            "lat": resource.lat,
            "lon": resource.lon,
            "skills": sorted(resource.skills),
            "available_start": resource.available_start,
            "available_end": resource.available_end,
            "max_jobs": resource.max_jobs,
        }
        for resource in resources
    ]


def serialize_requests(requests: list[Request]) -> list[dict[str, object]]:
    return [
        {
            "id": request.id,
            "title": request.title,
            "lat": request.lat,
            "lon": request.lon,
            "required_skills": sorted(request.required_skills),
            "start_hour": request.start_hour,
            "duration_hours": request.duration_hours,
            "priority": request.priority,
        }
        for request in requests
    ]

