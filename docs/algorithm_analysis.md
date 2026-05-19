# Algorithm Comparison Notes

## Setup
Domain: **Field Service Technician Allocation**

Hard constraints:
- Technician must have all required skills
- Request time must fit technician availability window
- No overlapping jobs per technician
- Per-technician maximum jobs per day

Soft constraints (optimization score):
- Minimize travel distance
- Prefer lower-utilization technicians (load penalty)
- Prefer higher-priority request completion (priority discount)

## Observed Comparison
- **Greedy** is fast and simple, but because it commits request-by-request, it can lock a specialist too early and force poorer later decisions.
- **Batch optimal (branch-and-bound search)** evaluates all feasible assignment combinations and gives globally better or equal objective score.

## When Difference Matters Most
- Tight skill constraints (few resources can serve some requests)
- Overlapping schedules where early assignment choices reduce later feasibility
- Priority-skewed workloads where high-priority requests should be protected even if local distance is worse

## Practical Trade-off
- Greedy is better for very large real-time workloads due to speed and incremental operation.
- Batch optimal is better for smaller planning windows where quality matters most.

