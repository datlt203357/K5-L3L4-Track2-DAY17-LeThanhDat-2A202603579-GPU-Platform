"""Section 2 · autoscaling policies.  YOU EDIT THIS FILE (policy_queue).

A policy is called every DECIDE_EVERY seconds with an observation and a dict it may use
as memory. It returns the number of workers it wants (the controller clamps to [MIN, MAX]).

    Obs fields:
      t            seconds since start
      waiting      tasks in the queue, not started
      running      tasks being served right now
      ready        workers that finished cold start and take work
      starting     workers still in cold start (they cost money, serve nothing)
      cpu          mean CPU utilisation of ready workers, 0..1
      cold_s       cold start of one worker, seconds (from your Section 1 result)
      capacity     tasks/s one ready worker can serve
"""
from __future__ import annotations

import math
from dataclasses import dataclass

MIN_WORKERS, MAX_WORKERS = 1, 16
DECIDE_EVERY = 5


@dataclass
class Obs:
    t: float
    waiting: int
    running: int
    ready: int
    starting: int
    cpu: float
    cold_s: float
    capacity: float


def policy_cpu(obs: Obs, mem: dict) -> int:
    """Baseline, shaped like the Kubernetes HPA: desired = ceil(current * metric / target),
    tolerance 10 %, scale-down only after the recommendation has stayed lower for 30 s."""
    target, tol, window = 0.60, 0.10, 30
    current = obs.ready + obs.starting
    ratio = obs.cpu / target
    desired = current if abs(ratio - 1) <= tol else math.ceil(current * ratio)
    hist = mem.setdefault("recs", [])
    hist.append((obs.t, desired))
    mem["recs"] = hist = [(t, d) for t, d in hist if obs.t - t <= window]
    if desired < current:
        desired = max(d for _, d in hist)
    return desired


def policy_queue(obs: Obs, mem: dict) -> int:
    """Estimate incoming work from changes in backlog and retain warm capacity."""
    previous_t, previous_waiting = mem.get("queue_sample", (obs.t - DECIDE_EVERY, 0))
    mem["queue_sample"] = (obs.t, obs.waiting)
    elapsed = max(1.0, obs.t - previous_t)
    growth = (obs.waiting - previous_waiting) / elapsed
    service_rate = obs.ready * obs.capacity if obs.waiting else obs.running
    incoming = max(0.0, service_rate + growth)

    # Pending workers serve nothing now, but help once they become ready.
    current = obs.ready + obs.starting
    cold = max(0.0, obs.cold_s)
    projected_queue = max(0.0, obs.waiting + min(growth, obs.capacity) * cold)
    drain_seconds = max(2 * DECIDE_EVERY, cold)
    desired = math.ceil((incoming + projected_queue / drain_seconds) / obs.capacity)
    desired = max(MIN_WORKERS, min(MAX_WORKERS, desired))
    if desired >= current or obs.waiting or obs.starting:
        mem.pop("quiet_since", None)
        return max(current, desired)

    quiet_since = mem.setdefault("quiet_since", obs.t)
    if obs.t - quiet_since < max(2 * DECIDE_EVERY, cold / 2):
        return current
    return desired


POLICIES = {"cpu": policy_cpu, "queue": policy_queue}
