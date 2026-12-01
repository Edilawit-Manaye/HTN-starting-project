"""Recursive HTN planning with backtracking, plus a greedy variant."""
from .actions import ActionError, apply_action, ACTIONS
from .domain import METHODS
from .trace import Trace
from .world import State

MAX_DEPTH = 100


def _is_primitive(task: str) -> bool:
    return task in ACTIONS


def _search(state, tasks, trace, depth, visited, allow_backtrack):
    if not tasks:
        return []
    if depth > MAX_DEPTH:
        trace.record("condition_failed", "search safeguard: depth limit exceeded", depth=depth)
        return None
    task = tasks[0]
    rest = list(tasks[1:])
    if _is_primitive(task):
        try:
            new_state = apply_action(state, task)
        except ActionError as exc:
            trace.record("condition_failed", f"{task}: {exc}", depth=depth)
            return None
        result = _search(new_state, rest, trace, depth + 1, visited, allow_backtrack)
        if result is None:
            return None
        return [task] + result
    if task not in METHODS:
        trace.record("condition_failed", f"unknown task: {task}", depth=depth)
        return None
    if task in visited:
        trace.record("condition_failed", f"{task}: cycle detected", depth=depth)
        return None
    trace.record("expand", task, depth=depth)
    new_visited = visited | {task}
    for method in METHODS.get(task, []):
        name = getattr(method, "__name__", repr(method))
        subtasks = method(state)
        if subtasks is None:
            trace.record("condition_failed", f"{task}: {name} not applicable", depth=depth + 1)
            continue
        trace.record("method", f"{task}: {name}", depth=depth + 1)
        result = _search(state, list(subtasks) + rest, trace, depth + 1, new_visited, allow_backtrack)
        if result is not None:
            return result
        trace.record("backtrack", f"{task}: {name}", depth=depth + 1)
        if not allow_backtrack:
            return None
    return None


def plan(state: State, tasks: list[str], trace: Trace) -> list[str] | None:
    tasks = list(tasks)
    result = _search(state, tasks, trace, 0, frozenset(), True)
    if result is None:
        trace.record("plan", "failure", depth=0)
    else:
        trace.record("plan", str(result), depth=0)
    return result


def greedy_plan(state: State, tasks: list[str], trace: Trace) -> list[str] | None:
    tasks = list(tasks)
    result = _search(state, tasks, trace, 0, frozenset(), False)
    if result is None:
        trace.record("plan", "failure", depth=0)
    else:
        trace.record("plan", str(result), depth=0)
    return result
