"""
M2: Synchronization lab (Lectures 8 and 9, Chapter 5).

Every demo uses REAL operating-system threads (threading.Thread)
and REAL locks and semaphores, as required by constraint C3.
"""


import random
import sys
import threading
import time
from collections import deque


BUFFER_SIZE = 5
RACE_ITERATIONS = 1_000_000
DEFAULT_SECONDS = 2.0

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
    # --------------------------------------------------
# LIVE EVENT LOG
# --------------------------------------------------

class EventLog:
    # Thread-safe live event log. A lock stops two threads
    # from printing on the same line at the same time.

    def __init__(self, verbose=True, out=print):
        self.start = time.perf_counter()
        self.lock = threading.Lock()
        self.verbose = verbose
        self.out = out

    def log(self, message):
        if not self.verbose:
            return

        with self.lock:
            elapsed = time.perf_counter() - self.start
            self.out(f"[{elapsed:6.3f}s] {message}")


# --------------------------------------------------
# BOUNDED BUFFER (PRODUCER-CONSUMER)
# --------------------------------------------------

class BoundedBuffer:
    # Lecture concept: bounded-buffer problem.
    #   mutex - Lock, protects the buffer itself (mutual exclusion)
    #   empty - Semaphore(size), counts free slots; producers wait on it
    #   full  - Semaphore(0), counts filled slots; consumers wait on it

    def __init__(self, size=BUFFER_SIZE):
        self.size = size
        self.items = deque()
        self.mutex = threading.Lock()
        self.empty = threading.Semaphore(size)
        self.full = threading.Semaphore(0)

        self.next_item = 1
        self.produced = 0
        self.consumed = 0
        self.max_occupancy = 0


def producer(buffer, number, stop, log):
    # Lecture concept: producer side of producer-consumer.
    # wait(empty) -> wait(mutex) -> add item -> signal(mutex) -> signal(full)
    while not stop.is_set():
        time.sleep(random.uniform(0.01, 0.08))

        # Timeout lets the thread notice the stop event instead of
        # blocking forever on a full buffer.
        if not buffer.empty.acquire(timeout=0.05):
            log.log(f"Producer-{number} waiting: buffer FULL")
            continue

        with buffer.mutex:
            item = buffer.next_item
            buffer.next_item += 1
            buffer.items.append(item)
            buffer.produced += 1
            occupancy = len(buffer.items)
            buffer.max_occupancy = max(buffer.max_occupancy, occupancy)
            log.log(f"Producer-{number} produced item {item:<3} "
                    f"buffer={list(buffer.items)} ({occupancy}/{buffer.size})")

        buffer.full.release()


def consumer(buffer, number, stop, log):
    # Lecture concept: consumer side of producer-consumer.
    # wait(full) -> wait(mutex) -> remove item -> signal(mutex) -> signal(empty)
    while not stop.is_set():
        # Consumers are a little slower, so the buffer fills up and
        # producers can be seen blocking on the `empty` semaphore.
        time.sleep(random.uniform(0.03, 0.12))

        if not buffer.full.acquire(timeout=0.05):
            log.log(f"Consumer-{number} waiting: buffer EMPTY")
            continue

        with buffer.mutex:
            item = buffer.items.popleft()
            buffer.consumed += 1
            occupancy = len(buffer.items)
            log.log(f"Consumer-{number} consumed item {item:<3} "
                    f"buffer={list(buffer.items)} ({occupancy}/{buffer.size})")

        buffer.empty.release()


def run_bounded_buffer(threads=2, seconds=DEFAULT_SECONDS,
                       verbose=True, out=print):
    # Lecture concept: producer-consumer synchronization with
    # one mutex and two counting semaphores. `threads` producers
    # and `threads` consumers share a buffer of size 5.
    check_range(threads, 1, 10, "Threads for bounded-buffer")
    check_range(seconds, 0.1, 30, "Seconds")

    out(f"SYNC bounded-buffer: producers={threads} consumers={threads} "
        f"buffer_size={BUFFER_SIZE} seconds={seconds:g}")

    buffer = BoundedBuffer(BUFFER_SIZE)
    stop = threading.Event()
    log = EventLog(verbose, out)

    workers = []

    for number in range(1, threads + 1):
        workers.append(threading.Thread(
            target=producer, args=(buffer, number, stop, log), daemon=True
        ))
        workers.append(threading.Thread(
            target=consumer, args=(buffer, number, stop, log), daemon=True
        ))

    for worker in workers:
        worker.start()

    time.sleep(seconds)
    stop.set()

    for worker in workers:
        worker.join()

    in_buffer = len(buffer.items)
    consistent = (
        buffer.produced == buffer.consumed + in_buffer
        and buffer.max_occupancy <= BUFFER_SIZE
    )

    out(f"PRODUCED={buffer.produced} CONSUMED={buffer.consumed} "
        f"IN_BUFFER={in_buffer} MAX_OCCUPANCY={buffer.max_occupancy}")

    if consistent:
        out("RESULT: OK (produced = consumed + in_buffer, "
            f"buffer never exceeded {BUFFER_SIZE})")
    else:
        out("RESULT: ERROR (buffer state is inconsistent)")

    return {
        "produced": buffer.produced,
        "consumed": buffer.consumed,
        "in_buffer": in_buffer,
        "max_occupancy": buffer.max_occupancy,
        "consistent": consistent,
    }
    # --------------------------------------------------
# DINING PHILOSOPHERS
# --------------------------------------------------

def philosopher(number, forks, meals, stop, log):
    # Lecture concept: dining philosophers, deadlock prevention by
    # resource ordering. Every philosopher picks up the LOWER-numbered
    # fork first, so a circular wait can never form (one Coffman
    # condition is broken) and the system cannot deadlock.
    left = number
    right = (number + 1) % len(forks)
    first, second = min(left, right), max(left, right)

    while not stop.is_set():
        log.log(f"Philosopher {number} is THINKING")
        time.sleep(random.uniform(0.01, 0.05))

        log.log(f"Philosopher {number} is HUNGRY")

        with forks[first]:
            log.log(f"Philosopher {number} picked up fork {first}")

            with forks[second]:
                log.log(f"Philosopher {number} picked up fork {second}")

                meals[number] += 1
                log.log(f"Philosopher {number} is EATING "
                        f"(meal {meals[number]})")
                time.sleep(random.uniform(0.01, 0.05))

        log.log(f"Philosopher {number} put down forks {first} and {second}")


def run_philosophers(count=5, seconds=DEFAULT_SECONDS,
                     verbose=True, out=print):
    # Lecture concept: dining philosophers with real threads and
    # one Lock per fork. Runs for `seconds`, then keeps running
    # until every philosopher has eaten at least once.
    check_range(count, 2, 20, "Philosophers")
    check_range(seconds, 0.1, 30, "Seconds")

    out(f"SYNC philosophers: philosophers={count} seconds={seconds:g}")

    forks = [threading.Lock() for _ in range(count)]
    meals = [0] * count
    stop = threading.Event()
    log = EventLog(verbose, out)

    workers = [
        threading.Thread(
            target=philosopher,
            args=(number, forks, meals, stop, log),
            daemon=True,
        )
        for number in range(count)
    ]

    for worker in workers:
        worker.start()

    time.sleep(seconds)

    # Make sure everyone has eaten before stopping (safety limit 10 s).
    deadline = time.perf_counter() + 10

    while min(meals) == 0 and time.perf_counter() < deadline:
        time.sleep(0.01)

    stop.set()

    # Watchdog: a thread still alive after the timeout is stuck.
    for worker in workers:
        worker.join(timeout=5)

    deadlocked = any(worker.is_alive() for worker in workers)
    everyone_ate = min(meals) >= 1

    out("MEALS: " + " ".join(
        f"P{number}={meals[number]}" for number in range(count)
    ))

    if everyone_ate and not deadlocked:
        out("RESULT: OK (no deadlock, every philosopher ate at least once)")
    else:
        out("RESULT: ERROR (deadlock or starvation detected)")

    return {
        "meals": list(meals),
        "everyone_ate": everyone_ate,
        "deadlocked": deadlocked,
    }
    # --------------------------------------------------
# DISPATCHER USED BY THE SHELL
# --------------------------------------------------

PROBLEMS = {
    "race": 2,
    "bounded-buffer": 2,
    "philosophers": 5,
}


def run_sync(problem, threads=None, seconds=DEFAULT_SECONDS,
             verbose=True, out=print):
    # Lecture concept: synchronization problems (Chapter 5).
    # Select and run one demo by name.
    if problem not in PROBLEMS:
        raise ValueError(
            "Choose race, bounded-buffer or philosophers."
        )

    if threads is None:
        threads = PROBLEMS[problem]

    if problem == "race":
        return run_race(threads, out=out)

    if problem == "bounded-buffer":
        return run_bounded_buffer(threads, seconds, verbose, out)

    return run_philosophers(threads, seconds, verbose, out)