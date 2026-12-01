"""
M6: Benchmark of all CPU scheduling algorithms (CLO 3).

Part 1: seeded workload generator. Three kinds of workload, each
with 50 processes: cpu-heavy, interactive and mixed.
Part 2: run one algorithm on a workload and collect its metrics.
"""

import random

from minios.pcb import PCB
from minios.scheduler import Scheduler

WORKLOADS = ("cpu-heavy", "interactive", "mixed")
NUM_PROCESSES = 50
ALGORITHMS = ("fcfs", "sjf", "srtf", "priority", "rr")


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


def run_algorithm(algo, processes, quantum=None):
    # Lecture concept: scheduling criteria (Chapter 6). Run one
    # algorithm and measure waiting, turnaround and response time,
    # CPU utilization, throughput and context switches.
    scheduler = Scheduler(processes)

    if algo == "fcfs":
        scheduler.fcfs()
    elif algo == "sjf":
        scheduler.sjf()
    elif algo == "srtf":
        scheduler.srtf()
    elif algo == "priority":
        scheduler.priority()
    elif algo == "rr":
        scheduler.round_robin(quantum)
    else:
        raise ValueError("Algorithm must be fcfs, sjf, srtf, priority or rr.")

    avg_wt, avg_tat, avg_rt = scheduler.calculate_averages()

    return {
        "algo": algo,
        "quantum": quantum if algo == "rr" else "",
        "avg_wt": round(avg_wt, 2),
        "avg_tat": round(avg_tat, 2),
        "avg_rt": round(avg_rt, 2),
        "cpu_util": round(scheduler.calculate_cpu_utilization(), 2),
        "throughput": round(scheduler.calculate_throughput(), 4),
        "switches": scheduler.context_switches,
    }
