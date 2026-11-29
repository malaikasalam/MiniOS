"""
M2: Synchronization lab (Lectures 8 and 9, Chapter 5).

Every demo uses REAL operating-system threads (threading.Thread)
and REAL locks and semaphores, as required by constraint C3.
"""

import sys
import threading
import time


RACE_ITERATIONS = 1_000_000


def check_range(value, low, high, label):
    # Validate a number; the shell turns ValueError into ERR 400.
    if value < low or value > high:
        raise ValueError(f"{label} must be between {low} and {high}.")


# --------------------------------------------------
# RACE CONDITION
# --------------------------------------------------

def add_one(value):
    # A function call between the read and the write gives Python
    # a point where it can switch threads, so read-add-write is
    # NOT atomic. This is the critical section.
    return value + 1


def unsafe_worker(shared, iterations):
    # Lecture concept: race condition. Two threads can read the
    # same old value, both add one, and one update is lost.
    for _ in range(iterations):
        value = shared["counter"]
        shared["counter"] = add_one(value)


def safe_worker(shared, iterations, lock):
    # Lecture concept: mutual exclusion. Only one thread at a time
    # can be inside the critical section (read, add, write).
    for _ in range(iterations):
        with lock:
            value = shared["counter"]
            shared["counter"] = add_one(value)


def run_counter_threads(threads, target, args):
    # Lecture concept: thread creation and join. Start the threads,
    # wait for all of them, return the elapsed time.
    workers = [
        threading.Thread(target=target, args=args, daemon=True)
        for _ in range(threads)
    ]

    start = time.perf_counter()

    for worker in workers:
        worker.start()

    for worker in workers:
        worker.join()

    return time.perf_counter() - start


def run_race(threads=2, iterations=RACE_ITERATIONS, out=print):
    # Lecture concept: critical-section problem. Run the counter
    # first with no lock (lost updates), then with a mutex lock.
    check_range(threads, 2, 8, "Threads for race")
    check_range(iterations, 1, 10_000_000, "Iterations")

    expected = threads * iterations

    out(f"SYNC race: threads={threads} increments={iterations} "
        f"expected_total={expected}")

    # Switch threads as often as possible so the race is visible.
    old_interval = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)

    try:
        shared = {"counter": 0}
        elapsed = run_counter_threads(
            threads, unsafe_worker, (shared, iterations)
        )
        unsafe_total = shared["counter"]
        out(f"WITHOUT LOCK: total={unsafe_total} "
            f"lost_updates={expected - unsafe_total} "
            f"time={elapsed:.2f}s")

        shared = {"counter": 0}
        lock = threading.Lock()
        elapsed = run_counter_threads(
            threads, safe_worker, (shared, iterations, lock)
        )
        safe_total = shared["counter"]
        out(f"WITH LOCK:    total={safe_total} "
            f"lost_updates={expected - safe_total} "
            f"time={elapsed:.2f}s")

    finally:
        sys.setswitchinterval(old_interval)

    return {
        "expected": expected,
        "unsafe_total": unsafe_total,
        "lost_updates": expected - unsafe_total,
        "safe_total": safe_total,
    }