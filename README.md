# Resource Allocation Engine (Django)

This project implements a **Field Service Resource Allocation Engine** that assigns mobile technicians to service requests while respecting constraints and comparing two algorithms side-by-side.

## What is included

- Django backend (`allocator` app)
- Two allocation strategies:
  - `greedy`: sequential local best choice
  - `batch_optimal`: branch-and-bound global optimization
- Constraint handling:
  - Hard: skill match, availability window, non-overlapping jobs, max jobs/day
  - Soft: travel distance, load-balancing penalty, request-priority discount
- Web dashboard with map visualization (Leaflet + OpenStreetMap)
- Interactive in-browser controls to tune weights and edit resources/requests JSON
- Algorithm comparison metrics and decision explanations
- Test suite
- Lightweight benchmark runner

## Project structure

- `resource_engine/`: Django project settings and root URLs
- `allocator/`: allocation algorithms, sample scenario data, views, static UI, tests
- `docs/algorithm_analysis.md`: brief comparison write-up
- `scripts/benchmark.py`: CLI benchmark harness

## Setup

1. Create and activate a Python virtual environment.
2. Install Python dependencies.
3. Install frontend package dependencies (requested deliverable).
4. Run migrations.
5. Start the server.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
npm install
python manage.py migrate
python manage.py runserver
```

Open: http://127.0.0.1:8000/

## Running tests

```powershell
python manage.py test
```

## Running benchmark harness

```powershell
python scripts/benchmark.py
```

## API endpoint

- `GET /api/allocate/`
  - Returns sample resources/requests plus side-by-side results (`greedy`, `batch_optimal`).

- `POST /api/allocate/`
  - Re-runs allocation for custom scenario payload from the UI.
  - Example payload shape:

```json
{
  "resources": [
    {
      "id": "tech-1",
      "name": "Alex",
      "lat": 40.758,
      "lon": -73.985,
      "skills": ["network", "electrical"],
      "available_start": 8,
      "available_end": 17,
      "max_jobs": 3
    }
  ],
  "requests": [
    {
      "id": "req-1",
      "title": "Network outage",
      "lat": 40.751,
      "lon": -73.99,
      "required_skills": ["network"],
      "start_hour": 10,
      "duration_hours": 2,
      "priority": 3
    }
  ],
  "weights": {
    "load_penalty_per_job": 5.0,
    "priority_discount_factor": 2.0,
    "unassigned_base_penalty": 90.0,
    "unassigned_priority_penalty": 30.0
  }
}
```

## Notes on algorithm comparison

See `docs/algorithm_analysis.md` for a concise analysis of when each strategy is preferable.

