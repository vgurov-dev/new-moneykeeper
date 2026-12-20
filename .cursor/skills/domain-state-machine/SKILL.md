---
name: domain-state-machine
description: "Use when modeling entity lifecycle with states and events; triggers include StrEnum status fields, transition tables, audit logs, invalid transition errors, conflict responses."
---

# domain-state-machine

## When to use

Domain entities with constrained statuses (orders, tasks, approvals). Implement in `service.py` with persistence in `repo.py`; expose via **fastapi-backend-delivery** problem+json on illegal transitions.

## Rules

- **MUST** represent states as `enum.StrEnum` stored as string columns.
- **MUST** define allowed transitions in a single table (dict or module constant), not scattered `if` chains.
- **MUST** expose one function `transition(entity, event, *, actor_id)` that validates, updates state, and writes audit rows.
- **MUST** reject illegal transitions with `Problem(status=409, title="Invalid transition", ...)`.
- **MUST** append-only audit log: `(entity_id, from_state, to_state, event, actor_id, at)`.
- **MUST NOT** mutate state from routers or repos without going through `transition()`.

## States and table

```python
from enum import StrEnum

class TaskState(StrEnum):
    draft = "draft"
    active = "active"
    done = "done"

TRANSITIONS: dict[tuple[TaskState, str], TaskState] = {
    (TaskState.draft, "submit"): TaskState.active,
    (TaskState.active, "complete"): TaskState.done,
}
```

## Transition core

```python
def apply_transition(task: Task, event: str, *, actor_id: UUID) -> Task:
    key = (TaskState(task.state), event)
    new_state = TRANSITIONS.get(key)
    if new_state is None:
        raise Problem(
            status=409,
            title="Invalid transition",
            detail=f"Cannot {event} from {task.state}",
        )
    audit = TaskAudit(
        task_id=task.id,
        from_state=task.state,
        to_state=new_state.value,
        event=event,
        actor_id=actor_id,
    )
    task.state = new_state.value
    return task, audit
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| `if status == "open": status = "closed"` in router | Central `transition()` |
| Magic strings in DB | `StrEnum` + migration check |
| No audit trail | Insert audit in same transaction |

## Code-gate checklist

- [ ] Diagram or table in module spec
- [ ] Tests for every allowed and forbidden edge
- [ ] 409 problem+json on forbidden event

## `check.sh` coverage

- **pytest** state matrix tests
- **pyright** on enums and service signatures

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `workers.kind` | Side effects on transition (notify) via outbox per **async-and-background-work** |
| `orm: none` | Same transition logic; audit via SQL repo |
