---
name: rca-bfs
description: >
  Root Cause Analysis via Breadth-First Search upstream traversal of a 
  service dependency graph. Used by SentryOps to find the deepest unhealthy
  node (the root cause) when a service failure is detected.
---

# Root Cause Analysis — BFS Playbook

## What it does
When a service failure alert is triggered, this skill walks the dependency graph
**upstream** (from the alerting service toward its dependencies) using
Breadth-First Search (BFS). At each node it checks whether that service is
healthy. The **deepest unhealthy node** in the BFS tree is the root cause.

## When to use it
- A service is reporting errors or is down.
- You need to distinguish between a *symptom* (e.g. `frontend` crashing) and
  the *root cause* (e.g. `database` is out of memory).
- You want to know the full cascade chain to understand blast radius.

## Algorithm (plain language)

```
Input:  failing_service (the service that triggered the alert)
Output: root_cause, propagation_chain[]

1. Fetch the dependency graph: Map<service, dependencies[]>
2. Initialize queue = [failing_service], visited = {}, chain = []
3. While queue is not empty:
   a. Dequeue next_service
   b. If next_service in visited → skip
   c. Mark next_service as visited
   d. Call get_metrics(next_service)
   e. If status == "down":
      - Add next_service to chain
      - Enqueue all of next_service's dependencies
4. The last (deepest) item added to chain is the root cause.
5. Return: root_cause = chain[-1], propagation_chain = chain
```

## Example

**Dependency graph:**
```
frontend  → payment-api
payment-api → auth-api, cache
auth-api  → database
```

**Failure scenario:** database runs out of memory → auth-api can't connect
→ payment-api auth calls fail → frontend checkout fails.

**BFS traversal from `frontend`:**
1. `frontend` — status: down ✓ add to chain
2. `payment-api` — status: down ✓ add to chain
3. `auth-api` — status: down ✓ add to chain
4. `cache` — status: healthy, skip
5. `database` — status: down ✓ add to chain, no further dependencies

**Result:**
- Propagation chain: `frontend → payment-api → auth-api → database`
- Root cause: `database`

## Tools required
| Tool | Purpose |
|------|---------|
| `get_dependency_graph()` | Returns the full dependency map |
| `get_metrics(service_name)` | Returns status + error_rate for a service |

## Output contract
The agent using this skill MUST output:
- `Propagation chain:` line with `→`-separated service names
- `Root cause:` line with the root cause service name
- `All affected services:` comma-separated list
