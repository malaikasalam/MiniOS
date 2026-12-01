"""
M6: Benchmark of all CPU scheduling algorithms (CLO 3).

Part 1: seeded workload generator. Three kinds of workload, each
with 50 processes: cpu-heavy, interactive and mixed.
"""

import random

from minios.pcb import PCB

WORKLOADS = ("cpu-heavy", "interactive", "mixed")
NUM_PROCESSES = 50


def make_burst(kind, rng):
    # Lecture concept: CPU-bound jobs have long CPU bursts and
    # interactive (I/O-bound) jobs have short ones (Chapter 6).
    if kind == "cpu-heavy":
        return rng.randint(20, 50)

    if kind == "interactive":
        return rng.randint(1, 5)

    # mixed: 80% short bursts, 20% long bursts
    if rng.random() < 0.8:
        return rng.randint(1, 5)
    return rng.randint(20, 50)


def make_workload(kind, seed, count=NUM_PROCESSES):
    # Lecture concept: a reproducible workload for comparing
    # schedulers. The same seed always gives the same processes.
    if kind not in WORKLOADS:
        raise ValueError("Workload must be cpu-heavy, interactive or mixed.")

    rng = random.Random(seed)
    processes = []
    arrival = 0

    for pid in range(1, count + 1):
        burst = make_burst(kind, rng)
        priority = rng.randint(1, 5)
        processes.append(PCB(pid, f"P{pid}", arrival, burst, priority))
        arrival += rng.randint(0, 4)

    return processes
